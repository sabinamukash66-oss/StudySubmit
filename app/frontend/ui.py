import html
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import plotly.express as px
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.frontend.components.landing import ASSETS, brand, illustration, landing
from app.frontend.components.testing import center

API = os.getenv("STUDYSUBMIT_API", "http://127.0.0.1:8000")
LOCAL = ZoneInfo("Asia/Almaty")
DEMO_MODE = os.getenv("STUDYSUBMIT_DEMO_MODE", "") == "1"
STATUS = {"submitted": "Жіберілді", "in_review": "Тексерілуде", "graded": "Бағаланды",
          "revision_required": "Қайта орындау қажет"}
CRITERIA = {
    "completion": ("Тапсырманың толық орындалуы", 40),
    "accuracy": ("Жауаптың дұрыстығы", 30),
    "quality": ("Жұмыстың сапасы", 20),
    "timeliness": ("Уақытында тапсыру", 10),
}
ROLE = {"student": "Студент", "teacher": "Оқытушы", "admin": "Әкімші"}
METRICS = {
    "assignments": "Тапсырмалар", "submissions": "Жіберілген жұмыстар", "pending": "Тексеруде",
    "active": "Белсенді", "due_soon": "Осы аптада", "average": "Орташа баға",
    "students": "Студенттер", "users": "Пайдаланушылар", "teachers": "Оқытушылар", "completed": "Орындалған жұмыстар",
    "overdue": "Мерзімі өткен", "reviewed": "Бағаланған жұмыстар",
}
AUDIT = {
    "account_registered": "Тіркелу", "account_created": "Тіркелгі құрылды", "account_deleted": "Тіркелгі жойылды",
    "account_updated": "Профиль жаңартылды", "login_denied": "Кіру қабылданбады",
    "login": "Кіру", "logout": "Шығу", "assignment_created": "Тапсырма құрылды",
    "assignment_updated": "Тапсырма жаңартылды", "assignment_deleted": "Тапсырма жойылды",
    "submission_created": "Жұмыс жіберілді", "submission_graded": "Баға қойылды",
    "submission_review_started": "Жұмыс тексеруге алынды", "submission_returned": "Жұмыс толықтыруға қайтарылды",
    "submission_resubmitted": "Жұмыс қайта жіберілді",
    "catalog_created": "Анықтамалық жазба қосылды", "catalog_updated": "Анықтамалық жазба жаңартылды",
    "catalog_deleted": "Анықтамалық жазба жойылды",
}


def api(method, path, *, binary=False, silent=False, **kwargs):
    token = st.session_state.get("token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        result = requests.request(method, API + path, headers=headers, timeout=(3, 20), **kwargs)
    except requests.RequestException:
        if not silent:
            st.error("Серверге қосылу мүмкін болмады.")
        return None
    if result.ok:
        return result.content if binary else (True if result.status_code == 204 else result.json())
    if result.status_code == 401 and token:
        st.session_state.pop("token", None)
        st.session_state.pop("user", None)
        st.rerun()
    if not silent:
        data = result.json() if "json" in result.headers.get("Content-Type", "") else {}
        detail = data.get("detail", "Сұрауды орындау мүмкін болмады.")
        messages = list(dict.fromkeys(field["message"] for field in data.get("fields", []) if field.get("message")))
        for message in messages or [detail]:
            st.error(message if isinstance(message, str) else "Енгізілген деректерді тексеріңіз.")
    return None


def banner(title, text):
    st.html(f'<section class="ss-banner"><p class="ss-kicker">{html.escape(text)}</p><h1>{html.escape(title)}</h1></section>')


def sign_in(email, password):
    result = api("POST", "/auth/login", json={"email": email, "password": password})
    if result:
        st.session_state.token = result["access_token"]
        st.query_params.clear()
        st.rerun()


def password_meter():
    st.html(r"""
      <div class="ss-strength" id="ss-strength">
        <progress max="3" value="0" aria-label="Құпиясөздің беріктігі"></progress>
        <span aria-live="polite">Құпиясөзді енгізіңіз</span>
      </div>
      <script>
        (() => {
          const meter = document.getElementById("ss-strength");
          const input = meter?.closest('[data-testid=stForm]')?.querySelector('input[aria-label="Құпиясөз"]');
          if (!input) return;
          const update = () => {
            const value = input.value;
            const length = Array.from(value).length;
            const score = Number(length >= 12 && length <= 128) +
                Number(new Set(value).size >= 6) +
                Number(/\p{L}/u.test(value) && /[\p{N}\p{P}\p{S}]/u.test(value));
            meter.querySelector("progress").value = score;
            meter.querySelector("span").textContent = value
                ? ["Әлсіз", "Әлсіз", "Шарттар толық орындалмады", "Талаптарға сай"][score]
                : "Құпиясөзді енгізіңіз";
          };
          input.oninput = update;
          update();
        })();
      </script>
    """, unsafe_allow_javascript=True)


def access(register):
    st.html(f'<div class="ss-auth-shell">{brand()}<a href="/" target="_self">Басты бет</a></div>')
    form_side, art_side = st.columns([.93, 1.14], gap="large")
    with art_side:
        st.html(f"""
          <section class="ss-auth-art">
            <p class="ss-kicker">Университеттің цифрлық оқу кеңістігі</p>
            <h2>Білімге<br><span>бір қадам.</span></h2>
            <img src="{illustration()}" alt="" aria-hidden="true">
            <p>Тапсырмаларды орындаңыз, бағалар мен оқытушының кері байланысын бір жерден қараңыз.</p>
          </section>
        """)
    with form_side:
        title = "Тіркелу" if register else "Жүйеге кіру"
        subtitle = "Оқу тобыңызды таңдап, студент тіркелгісін ашыңыз." if register else "Электрондық поштаңыз бен құпиясөзіңізді енгізіңіз."
        st.html(f'<section class="ss-panel-intro"><h1>{title}</h1><p>{subtitle}</p></section>')
        groups = {item["id"]: item["name"] for item in (api("GET", "/auth/groups") or [])} if register else {}
        if register and not groups:
            st.info("Тіркелу үшін әкімші оқу тобын қосуы керек.")
            return
        with st.form("auth"):
            if register:
                name = st.text_input("Аты-жөніңіз")
                group = st.selectbox("Оқу тобы", list(groups), format_func=groups.get, index=None,
                                     placeholder="Оқу тобын таңдаңыз")
            email = st.text_input("Электрондық пошта")
            password = st.text_input("Құпиясөз", type="password")
            if register:
                st.caption("12–128 таңба және кемінде 6 түрлі таңба қажет. Әріп пен сан немесе арнайы таңба болуы керек.")
                password_meter()
            if st.form_submit_button("Тіркелу" if register else "Кіру", type="primary", width="stretch"):
                if register and not api("POST", "/auth/register",
                                        json={"email": email, "password": password, "name": name, "group_id": group}):
                    return
                sign_in(email, password)
        if register:
            st.html('<div class="ss-auth-switch">Тіркелгіңіз бар ма? <a href="?view=login" target="_self">Кіру</a></div>')
        else:
            st.html('<div class="ss-auth-switch">Тіркелгіңіз жоқ па? <a href="?view=register" target="_self">Тіркелу</a></div>')
            if DEMO_MODE:
                with st.expander("Оқу демосы · үш рөл"):
                    from app.demo import DEMO_PASSWORD

                    st.caption("Бұл бөлім тек арнайы оқу демосында көрсетіледі.")
                    for column, (role, label) in zip(st.columns(3), ROLE.items()):
                        if column.button(label, key=f"demo-{role}", width="stretch"):
                            sign_in(f"{role}@study.local", DEMO_PASSWORD)


def parse_timestamp(value):
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)


def format_deadline(value):
    return parse_timestamp(value).astimezone(LOCAL).strftime("%d.%m.%Y %H:%M") if value else "—"


def initials(name):
    return "".join(fragment[0].upper() for fragment in name.split()[:2]) or "S"


def status_name(row):
    return STATUS.get(row.get("status"), "Бағаланды" if row.get("score") is not None else "Жіберілді")


def metric_cards(summary, keys):
    for column, key in zip(st.columns(len(keys)), keys):
        value = summary.get(key)
        column.metric(METRICS.get(key, key), value if value is not None else "—")


def dashboard(user, summary):
    role = user["role"]
    given_name = user["name"].split()[0] if user["name"].split() else user["name"]
    st.html(f"""
      <section class="ss-workhero">
        <span class="ss-avatar" aria-hidden="true">{html.escape(initials(user["name"]))}</span>
        <div><p class="ss-kicker">{ROLE[role]}</p><h1>Сәлем, {html.escape(given_name)}!</h1></div>
        <img src="{illustration()}" alt="" aria-hidden="true">
      </section>""")
    keys = {
        "student": ["assignments", "completed", "overdue", "average"],
        "teacher": ["students", "active", "pending", "reviewed", "average"],
        "admin": ["users", "teachers", "students", "assignments", "submissions"],
    }[role]
    metric_cards(summary, keys)
    if role == "admin":
        left, right = st.columns([1.14, 1])
        with left:
            st.subheader("Пайдаланушылар құрамы")
            values = [summary.get("students", 0), summary.get("teachers", 0), max(
                0, summary.get("users", 0) - summary.get("students", 0) - summary.get("teachers", 0))]
            if sum(values):
                chart = px.pie(names=list(ROLE.values()), values=values, hole=.72,
                               color_discrete_sequence=["#3f3ae6", "#8a6cfa", "#badf79"])
                chart.update_layout(margin=dict(t=25, b=25, l=25, r=25), height=300)
                st.plotly_chart(chart, width="stretch")
        with right:
            system_health()
        return
    if role == "student":
        progress = summary.get("progress_percentage", 0)
        st.progress(max(0, min(100, round(progress))), text=f"Оқу ілгерілеуі · {progress:g}%")
    assignments_data = api("GET", "/assignments") or []
    submissions_data = api("GET", "/submissions") or []
    chart, dates = st.columns([1.48, 1])
    with chart:
        st.subheader("Үлгерім" if role == "student" else "Топтар бойынша орташа балл")
        if role == "student":
            scores = [{"Тапсырма": row["title"], "Баға": row["score"]} for row in reversed(submissions_data) if row["score"] is not None]
            if scores:
                trend = px.line(scores, x="Тапсырма", y="Баға", markers=True, range_y=[0, 103],
                                color_discrete_sequence=["#5e49f1"])
                trend.update_traces(line_width=4, marker_size=10)
                trend.update_layout(height=305, margin=dict(t=24, b=30, l=20, r=20))
                st.plotly_chart(trend, width="stretch")
            else:
                st.info("Бағалар жарияланғаннан кейін график осында шығады.")
        else:
            averages = [{"Топ": row["group_name"], "Орташа балл": row["average_score"]}
                        for row in summary.get("group_averages", []) if row["average_score"] is not None]
            if averages:
                groups = px.bar(averages, x="Топ", y="Орташа балл", range_y=[0, 103], color_discrete_sequence=["#6450f5"])
                groups.update_layout(height=305, margin=dict(t=24, b=30, l=20, r=20))
                st.plotly_chart(groups, width="stretch")
            else:
                st.info("Топтарда бағаланған жұмыс жоқ.")
    with dates:
        st.subheader("Алдағы мерзімдер")
        instant = datetime.now(timezone.utc)
        upcoming = sorted((row for row in assignments_data if parse_timestamp(row["deadline"]) > instant),
                          key=lambda row: parse_timestamp(row["deadline"]))
        if not upcoming:
            st.info("Алдағы тапсырма мерзімдері жоқ.")
        for item in upcoming[:5]:
            st.html(f'<div class="ss-deadline"><time>{format_deadline(item["deadline"])}</time>'
                    f'<strong>{html.escape(item["title"])}</strong></div>')
    st.subheader("Соңғы жіберілген жұмыстар")
    show_table(submissions_data[:5])


def system_health():
    st.subheader("Жүйенің күйі")
    status = api("GET", "/health", silent=True)
    if status:
        st.success("Backend және дерекқор қолжетімді")
    else:
        st.warning("Қызметтің күйін анықтау мүмкін болмады.")


def show_table(rows, journal=False):
    if not rows:
        st.info("Сүзгіге сәйкес тапсырылған жұмыс табылмады.")
        return
    records = []
    for row in rows:
        maximum = row.get("max_score") or 100
        score = row["score"]
        result = {
            "Пән": row.get("subject_name") or "—",
            "Тапсырма": row["title"],
            "Студент": row.get("student_name") or "—",
            "Топ": row.get("group_name") or "—",
            "Күйі": status_name(row),
            "Балл": score,
            "Файл": row["filename"],
            "Пікір": row["comment"] or "—",
        }
        if journal:
            result.update({"Ең жоғары балл": maximum, "Орындалуы (%)": round(100 * score / maximum, 1) if score is not None else None,
                           "Тексерілген күні": format_deadline(row.get("reviewed_at"))})
        records.append(result)
    st.dataframe(records, hide_index=True, width="stretch",
                 column_config={"Балл": st.column_config.NumberColumn(format="%d"),
                                "Орындалуы (%)": st.column_config.NumberColumn(format="%.1f%%")})


def my_subjects():
    subjects = api("GET", "/subjects/progress") or []
    if not subjects:
        st.info("Оқу тобыңызға әзірге пән тапсырмалары берілген жоқ.")
    for start in range(0, len(subjects), 2):
        for column, subject in zip(st.columns(2), subjects[start:start + 2]):
            average = subject["average_score"]
            average_label = f"{average:g} / 100" if average is not None else "—"
            teachers = html.escape(", ".join(subject["teacher_names"]) or "Оқытушы көрсетілмеген")
            progress = subject["progress_percentage"]
            column.html(f"""
              <article class="ss-course">
                <p class="ss-kicker">{teachers}</p><h3>{html.escape(subject["subject_name"])}</h3>
                <p>{subject["completed_count"]} / {subject["assignment_count"]} жұмыс · Орташа балл {average_label}</p>
                <progress max="100" value="{progress}" aria-label="Пән бойынша орындалуы"></progress><p>{progress:g}% орындалды</p>
              </article>
            """)


def feedback(result, text):
    if result is not None:
        st.session_state.notice = text
        st.rerun()


def assignment_form(item, groups, subjects):
    identifier = item["id"] if item else None
    if not (groups and subjects):
        st.info("Әкімші алдымен оқу тобы мен пәнді қосуы керек.")
        return
    with st.form(f"assignment_{identifier}"):
        title = st.text_input("Тапсырма атауы", value=item["title"] if item else "")
        description = st.text_area("Сипаттама", value=item["description"] if item else "")
        subject = st.selectbox("Пән", list(subjects), index=list(subjects).index(item["subject_id"]) if item else 0, format_func=subjects.get)
        group = st.selectbox("Топ", list(groups), index=list(groups).index(item["group_id"]) if item else 0, format_func=groups.get)
        deadline = datetime.fromisoformat(item["deadline"]).astimezone(LOCAL) if item else datetime.now(LOCAL) + timedelta(days=7)
        day, clock = st.columns(2)
        due = day.date_input("Тапсыру күні", value=deadline.date())
        at = clock.time_input("Тапсыру уақыты", value=deadline.time())
        if st.form_submit_button("Сақтау", type="primary"):
            payload = dict(title=title, description=description, subject_id=subject, group_id=group,
                           deadline=datetime.combine(due, at, tzinfo=LOCAL).isoformat())
            feedback(api("PUT" if item else "POST", f"/assignments/{identifier}" if item else "/assignments", json=payload),
                     "Тапсырма сақталды.")


def assignment_status(item, row):
    if row:
        code = row.get("status")
        tone = "good" if code == "graded" else "warn"
        return code, status_name(row), tone
    if parse_timestamp(item["deadline"]) <= datetime.now(timezone.utc):
        return None, "Мерзімі өткен", "late"
    return None, "Тапсыруға болады", "good"


def prepare_download(row, key):
    if st.button("Файлды дайындау", key=f"prepare-{key}"):
        content = api("GET", f'/submissions/{row["id"]}/file', binary=True)
        if content is not None:
            st.download_button("Файлды жүктеу", content, file_name=row["filename"], key=f"download-{key}", on_click="ignore")


def assignments(role):
    subjects = {row["id"]: row["name"] for row in (api("GET", "/catalog/subjects") or [])}
    groups = {row["id"]: row["name"] for row in (api("GET", "/catalog/groups") or [])}
    if role == "teacher":
        with st.expander("Жаңа тапсырма құру"):
            assignment_form(None, groups, subjects)
    search, filter_column = st.columns(2)
    term = search.text_input("Тапсырма іздеу")
    subject = filter_column.selectbox("Пән бойынша сүзгі", [None, *subjects], format_func=lambda value: subjects.get(value, "Барлық пәндер"))
    params = {"search": term, **({"subject_id": subject} if subject is not None else {})}
    rows = api("GET", "/assignments", params=params) or []
    previous = {row["assignment_id"]: row for row in (api("GET", "/submissions") or [])} if role == "student" else {}
    if not rows:
        st.info("Сүзгіге сәйкес тапсырма табылмады.")
    if role == "student" and rows:
        by_id = {item["id"]: item for item in rows}
        selected = st.selectbox("Тапсырманы ашу", list(by_id),
                                format_func=lambda identifier: by_id[identifier]["title"])
        item = by_id[selected]
        row = previous.get(selected)
        code, label, tone = assignment_status(item, row)
        subject_name = html.escape(subjects.get(item["subject_id"], "Пән"))
        with st.container(border=True, key=f"student-task-{selected}"):
            st.subheader(item["title"])
            st.html(f'<div class="ss-task-meta"><span class="ss-chip">{subject_name}</span>'
                    f'<span class="ss-chip">{format_deadline(item["deadline"])}</span>'
                    f'<span class="ss-chip">100 балл</span><span class="ss-chip ss-chip-{tone}">{label}</span></div>'
                    f'<p class="ss-task-copy">{html.escape(item["description"])}</p>')
            if row:
                st.caption(f"Алдыңғы файл · {row['filename']}")
                if row.get("comment"):
                    st.write(row["comment"])
                prepare_download(row, f"assignment-{selected}")
            if code == "revision_required" or (not row and tone != "late"):
                with st.form(f"submission_{selected}"):
                    file = st.file_uploader("Жұмыс файлы (10 МБ дейін)", type=["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip", "rar"])
                    if st.form_submit_button("Жұмысты қайта жіберу" if row else "Жұмысты жіберу", type="primary"):
                        if file:
                            feedback(api("POST", f"/submissions/{selected}", files={"file": (file.name, file.getvalue(), file.type)}),
                                     "Жұмыс жіберілді.")
                        else:
                            st.warning("Файлды таңдаңыз.")
        return
    for item in rows:
        identifier = item["id"]
        subject_name = subjects.get(item["subject_id"], "Пән")
        with st.expander(f'{item["title"]}  /  {subject_name}', key=f"assignment-panel-{identifier}"):
            st.html(f'<div class="ss-task-meta"><span class="ss-chip">{html.escape(subject_name)}</span>'
                    f'<span class="ss-chip">{format_deadline(item["deadline"])}</span><span class="ss-chip">100 балл</span></div>'
                    f'<p class="ss-task-copy">{html.escape(item["description"])}</p>')
            if role == "teacher":
                assignment_form(item, groups, subjects)
                confirm = st.checkbox("Тапсырманы жоюды растаймын", key=f"confirm_{identifier}")
                if st.button("Тапсырманы жою", key=f"delete_{identifier}", disabled=not confirm):
                    feedback(api("DELETE", f"/assignments/{identifier}"), "Тапсырма жойылды.")


def submission_filters(rows, role, key):
    options = {
        "subject_id": {row["subject_id"]: row["subject_name"] for row in rows if row.get("subject_id") is not None},
        "status": STATUS,
    }
    if role == "teacher":
        options["group_id"] = {row["group_id"]: row["group_name"] for row in rows if row.get("group_id") is not None}
        options["student_id"] = {row["student_id"]: row["student_name"] for row in rows if row.get("student_id") is not None}
    labels = {"subject_id": "Пән", "status": "Жұмыс күйі", "group_id": "Топ", "student_id": "Студент"}
    columns = st.columns(len(options))
    for column, (field, choices) in zip(columns, options.items()):
        value = column.selectbox(labels[field], [None, *choices], key=f"{key}-{field}",
                                 format_func=lambda value, choices=choices: choices.get(value, "Барлығы"))
        if value is not None:
            rows = [row for row in rows if row.get(field) == value]
    return rows


def review_form(row):
    choice = row["id"]
    if row.get("status") == "submitted" and st.button("Тексеруді бастау"):
        feedback(api("PUT", f"/submissions/{choice}/review", json={"status": "in_review", "comment": ""}),
                 "Жұмыс тексеруге алынды.")
    if row.get("status") == "revision_required":
        st.info("Студент түзетілген жұмысты жібергеннен кейін баға қоя аласыз.")
        return
    with st.container(border=True):
        st.subheader("Критерийлер бойынша бағалау")
        previous = row.get("criteria") or {}
        values = {}
        for column, (key, (label, maximum)) in zip(st.columns(4), CRITERIA.items()):
            values[key] = column.number_input(f"{label} · {maximum} балл", min_value=0, max_value=maximum,
                                              value=previous.get(key) or 0, key=f"rubric-{choice}-{key}")
        st.html(f'<p class="ss-task-meta"><span class="ss-chip ss-chip-good">Жиынтық балл {sum(values.values())} / 100</span></p>')
        comment = st.text_area("Оқытушы пікірі", value=row["comment"] or "", key=f"feedback-{choice}")
        save, revise = st.columns(2)
        if save.button("Бағаны сақтау", type="primary"):
            feedback(api("PUT", f"/submissions/{choice}/grade", json={"criteria": values, "comment": comment}),
                     "Баға сақталды.")
        if revise.button("Қайта орындауға жіберу"):
            if not comment.strip():
                st.warning("Жұмысты қайтару үшін оқытушы пікірін енгізіңіз.")
            else:
                feedback(api("PUT", f"/submissions/{choice}/review",
                             json={"status": "revision_required", "comment": comment}), "Жұмыс толықтыруға қайтарылды.")


def submissions(role, journal=False):
    key = "journal" if journal else "work"
    rows = submission_filters(api("GET", "/grades" if journal else "/submissions") or [], role, key)
    if journal:
        grades = [row["score"] for row in rows if row["score"] is not None]
        count, average = st.columns(2)
        count.metric("Бағаланған жұмыстар", len(grades))
        average.metric("Орташа балл", round(sum(grades) / len(grades), 1) if grades else "—")
        subject_scores = {}
        for row in rows:
            if row["score"] is not None:
                subject_scores.setdefault(row.get("subject_name") or "Пән", []).append(row["score"])
        if subject_scores:
            stats = [{"Пән": subject, "Орташа балл": round(sum(values) / len(values), 1)} for subject, values in subject_scores.items()]
            trend = px.bar(stats, x="Пән", y="Орташа балл", range_y=[0, 105], color_discrete_sequence=["#5b47ee"])
            trend.update_layout(height=260, margin=dict(t=24, b=30, l=20, r=20))
            st.plotly_chart(trend, width="stretch")
    show_table(rows, journal=journal)
    lookup = {row["id"]: row for row in rows}
    if not rows:
        return
    choice = st.selectbox("Жіберілген жұмысты таңдаңыз", list(lookup), key=f"{key}-selected",
                          format_func=lambda i: f'{lookup[i]["title"]} / {lookup[i]["filename"]} (№{i})')
    row = lookup[choice]
    prepare_download(row, key)
    if role == "teacher":
        review_form(row)
    elif journal and row.get("comment"):
        st.info(row["comment"])


def manage_users(role_filter=None):
    rows = {row["id"]: row for row in api("GET", "/users") or []
            if role_filter is None or row["role"] == role_filter}
    groups = {row["id"]: row["name"] for row in api("GET", "/catalog/groups") or []}
    group_choices = [None, *groups]

    def format_group(value):
        return groups.get(value, "Топсыз")

    with st.expander("Жаңа пайдаланушы қосу"):
        with st.form("new-user"):
            name = st.text_input("Аты-жөні")
            email = st.text_input("Электрондық пошта")
            password = st.text_input("Құпиясөз", type="password")
            role = st.selectbox("Рөл", list(ROLE), index=list(ROLE).index(role_filter) if role_filter else 0, format_func=ROLE.get)
            group = st.selectbox("Оқу тобы", group_choices, format_func=format_group)
            if st.form_submit_button("Пайдаланушыны қосу", type="primary"):
                feedback(api("POST", "/users", json=dict(name=name, email=email, password=password,
                             role=role, group_id=group)), "Тіркелгі құрылды.")
    if not rows:
        return
    term = st.text_input("Пайдаланушы іздеу").casefold()
    activity = st.selectbox("Тіркелгі күйі", [None, True, False],
                            format_func=lambda value: {None: "Барлығы", True: "Белсенді", False: "Өшірілген"}[value])
    keys = [key for key, row in rows.items() if term in (row["name"] + row["email"]).casefold()
            and (activity is None or row["active"] == activity)]
    if keys:
        st.dataframe([{"Аты-жөні": rows[key]["name"], "Электрондық пошта": rows[key]["email"],
                       "Рөл": ROLE[rows[key]["role"]], "Топ": format_group(rows[key]["group_id"]),
                       "Белсенді": rows[key]["active"]} for key in keys], hide_index=True, width="stretch",
                     column_config={"Белсенді": st.column_config.CheckboxColumn()})
    if not keys:
        st.info("Пайдаланушы табылмады.")
        return
    selected = st.selectbox("Пайдаланушы", keys, format_func=lambda key: f'{rows[key]["name"]} / {rows[key]["email"]}')
    row = rows[selected]
    with st.form(f"user_{selected}"):
        name = st.text_input("Аты-жөні", row["name"])
        role = st.selectbox("Рөл", list(ROLE), index=list(ROLE).index(row["role"]), format_func=ROLE.get)
        group = st.selectbox("Оқу тобы", group_choices, index=group_choices.index(row["group_id"]), format_func=format_group)
        active = st.checkbox("Белсенді тіркелгі", value=row["active"])
        if st.form_submit_button("Өзгерісті сақтау", type="primary"):
            feedback(api("PUT", f"/users/{selected}", json=dict(name=name, role=role, group_id=group, active=active)), "Профиль жаңартылды.")

    confirmed = st.checkbox("Тіркелгіні жоюды растаймын", key=f"remove_user_{selected}")
    if st.button("Тіркелгіні жою", disabled=not confirmed):
        feedback(api("DELETE", f"/users/{selected}"), "Тіркелгі жойылды.")


def catalog(kind):
    path = f"/catalog/{kind}"
    choices = {row["id"]: row["name"] for row in api("GET", path) or []}
    selected = st.selectbox("Жазба", [None, *choices], format_func=lambda key: choices.get(key, "Жаңа жазба"), key=f"catalog_{kind}")
    with st.form(f"{kind}_{selected}"):
        name = st.text_input("Атауы", choices.get(selected, ""))
        if st.form_submit_button("Сақтау", type="primary"):
            feedback(api("PUT" if selected else "POST", f"{path}/{selected}" if selected else path, json={"name": name}), "Жазба сақталды.")
    if selected and st.button("Жазбаны жою", key=f"remove_{kind}"):
        feedback(api("DELETE", f"{path}/{selected}"), "Жазба жойылды.")


def role_permissions():
    st.subheader("Рөлдер және қолжетімділік")
    st.dataframe([
        {"Рөл": "Студент", "Рұқсаттар": "Өз тобының тапсырмалары, өз жұмыстары және бағалары"},
        {"Рөл": "Оқытушы", "Рұқсаттар": "Өз тапсырмаларын басқару, сол тапсырмалардың жұмыстарын тексеру және бағалау"},
        {"Рөл": "Әкімші", "Рұқсаттар": "Пайдаланушылар, рөлдер, оқу топтары, пәндер, аудит және жүйе күйі"},
    ], hide_index=True, width="stretch")
    st.caption("Пайдаланушының рөлін өзгерту үшін «Пайдаланушылар» бөлімін ашыңыз.")


def audit_log():
    rows = api("GET", "/audit") or []
    choices = {row["event"]: AUDIT.get(row["event"], row["event"]) for row in rows}
    event = st.selectbox("Әрекет", [None, *choices], format_func=lambda item: choices.get(item, "Барлығы"))
    term = st.text_input("Пайдаланушы нөмірі")
    records = [{"Әрекет": choices[row["event"]], "Пайдаланушы №": row["actor_id"],
                "Уақыт": format_deadline(row["timestamp"])} for row in rows
               if (event is None or row["event"] == event)
               and (not term.strip() or term.strip() == str(row["actor_id"]))]
    if records:
        st.dataframe(records, hide_index=True, width="stretch")
    else:
        st.info("Сүзгіге сәйкес журнал жазбасы жоқ.")


def navigation(user):
    role = user["role"]
    main_pages = {
        "student": ["Шолу", "Менің пәндерім", "Тапсырмалар", "Бағалар журналы", "Жіберілген жұмыстар"],
        "teacher": ["Шолу", "Тапсырмалар", "Жіберілген жұмыстар", "Бағалар журналы"],
        "admin": ["Шолу", "Пайдаланушылар", "Студенттер", "Оқытушылар", "Академиялық топтар", "Пәндер",
                  "Рөлдер және қолжетімділік", "Қауіпсіздік журналы", "Жүйенің күйі", "Тестілеуді басқару орталығы"],
    }[role]
    current = st.session_state.get("navigation", "Шолу")
    if current not in main_pages:
        current = "Шолу"
    with st.sidebar:
        st.html(brand(link=False))
        st.html(f'<div class="ss-profile"><span class="ss-avatar" aria-hidden="true">{html.escape(initials(user["name"]))}</span>'
                f'<div><strong>{html.escape(user["name"])}</strong><small>{ROLE[role]}</small></div></div>')
        for page in main_pages:
            if st.button(page, key=f"nav-{page}", type="primary" if current == page else "secondary", width="stretch"):
                st.session_state.navigation = page
                st.rerun()
        if st.button("Шығу", width="stretch"):
            if api("DELETE", "/auth/session"):
                st.session_state.clear()
                st.rerun()
    return current


def main():
    st.set_page_config(page_title="StudySubmit", layout="wide", initial_sidebar_state="auto")
    st.html(ASSETS / "theme.css")
    if not st.session_state.get("token"):
        view = st.query_params.get("view")
        if view in {"login", "register"}:
            access(view == "register")
        else:
            landing()
        return
    user = api("GET", "/auth/me")
    if not user:
        return
    role = user["role"]
    page = navigation(user)
    if page != "Шолу":
        banner(page, ROLE[role])
    if notice := st.session_state.pop("notice", None):
        st.success(notice)
    if page == "Шолу":
        dashboard(user, api("GET", "/dashboard") or {})
    elif page == "Тапсырмалар":
        assignments(role)
    elif page == "Менің пәндерім":
        my_subjects()
    elif page == "Жіберілген жұмыстар":
        submissions(role)
    elif page == "Бағалар журналы":
        submissions(role, journal=True)
    elif page == "Пайдаланушылар":
        manage_users()
    elif page == "Студенттер":
        manage_users("student")
    elif page == "Оқытушылар":
        manage_users("teacher")
    elif page == "Академиялық топтар":
        catalog("groups")
    elif page == "Пәндер":
        catalog("subjects")
    elif page == "Рөлдер және қолжетімділік":
        role_permissions()
    elif page == "Жүйенің күйі":
        system_health()
    elif page == "Қауіпсіздік журналы":
        audit_log()
    else:
        center()


main()
