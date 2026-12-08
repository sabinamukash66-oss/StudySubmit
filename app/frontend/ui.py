import html
import json
import os
import sys
import xml.etree.ElementTree as ET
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
    st.html(f'<header class="ss-page-heading"><p>{html.escape(text)}</p><h1>{html.escape(title)}</h1></header>')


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
                phone = st.text_input("Байланыс телефоны (міндетті емес)")
                faculty = st.text_input("Факультет (міндетті емес)")
                specialty = st.text_input("Мамандығы (міндетті емес)")
                study_year = st.number_input("Оқу курсы", min_value=1, max_value=7, value=1)
            email = st.text_input("Электрондық пошта")
            password = st.text_input("Құпиясөз", type="password")
            if register:
                st.caption("12–128 таңба және кемінде 6 түрлі таңба қажет. Әріп пен сан немесе арнайы таңба болуы керек.")
                password_meter()
            if st.form_submit_button("Тіркелу" if register else "Кіру", type="primary", width="stretch"):
                if register and not api("POST", "/auth/register",
                                        json={"email": email, "password": password, "name": name, "group_id": group,
                                              "phone": phone or None, "faculty": faculty or None,
                                              "specialty": specialty or None, "study_year": study_year}):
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


def sort_null_last(items, value_for, *, reverse=False):
    keyed = [(item, value_for(item)) for item in items]
    present = [(item, value) for item, value in keyed if value is not None]
    missing = [item for item, value in keyed if value is None]
    present.sort(key=lambda pair: pair[1], reverse=reverse)
    return [item for item, _ in present] + missing


def render_record_cards(records):
    """Render sortable/filtered records as readable academic list cards."""
    if not records:
        return
    cards = []
    for record in records:
        title = html.escape(str(record.get("title") or "—"))
        identifier = f'<span class="ss-record-id">№ {html.escape(str(record["id"]))}</span>' if record.get("id") else ""
        tags = "".join(f'<span class="ss-record-tag">{html.escape(str(tag))}</span>'
                       for tag in record.get("tags", []) if tag not in (None, "", "—"))
        fields = "".join(
            f'<div class="ss-record-field"><span>{html.escape(str(label))}</span>'
            f'<strong>{html.escape(str(value if value not in (None, "") else "—"))}</strong></div>'
            for label, value in record.get("fields", [])
        )
        cards.append(
            f'<article class="ss-record-card"><header><div><h3>{title}</h3>{tags}</div>'
            f'{identifier}</header>'
            f'<div class="ss-record-fields">{fields}</div></article>'
        )
    st.html('<section class="ss-record-list">' + "".join(cards) + '</section>')


def metric_cards(summary, keys):
    for column, key in zip(st.columns(len(keys)), keys):
        value = summary.get(key)
        column.metric(METRICS.get(key, key), value if value is not None else "—")


def dashboard(user, summary):
    role = user["role"]
    given_name = user["name"].split()[0] if user["name"].split() else user["name"]
    st.html(f"""
      <section class="ss-workspace-heading">
        <div><p class="ss-kicker">STUDYSUBMIT · {html.escape(ROLE[role])}</p>
        <h1>Сәлем, {html.escape(given_name)}!</h1>
        <p>Оқу тапсырмалары, бағалар және кері байланыс бір жұмыс кеңістігінде.</p></div>
        <span class="ss-avatar" aria-hidden="true">{html.escape(initials(user["name"]))}</span>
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
        result = {"title": row["title"], "id": row["id"],
                  "tags": [row.get("subject_name") or "Пән көрсетілмеген", row.get("group_name") or "Топ көрсетілмеген",
                           status_name(row), f'{score} / {maximum} балл' if score is not None else "Баға күтілуде"],
                  "fields": [("Студент", row.get("student_name") or "—"), ("Файл", row["filename"]),
                             ("Жіберілген күні", format_deadline(row.get("submitted"))), ("Оқытушы пікірі", row["comment"] or "—")]}
        if journal:
            result["fields"].extend([("Ең жоғары балл", maximum),
                                     ("Орындалуы", f'{round(100 * score / maximum, 1)}%' if score is not None else "—"),
                                     ("Тексерілген күні", format_deadline(row.get("reviewed_at")))])
        records.append(result)
    render_record_cards(records)


def my_subjects():
    subjects = api("GET", "/subjects/progress") or []
    if not subjects:
        st.info("Оқу тобыңызға әзірге пән тапсырмалары берілген жоқ.")
        return
    controls = st.columns([2.2, 1.2, 1.2, 1])
    term = controls[0].text_input("Пәнді немесе оқытушыны іздеу", key="my-subject-search").strip().casefold()
    completion = controls[1].selectbox("Орындалуы", ["Барлығы", "Аяқталмаған", "Толық орындалған"], key="my-subject-progress-filter")
    sort_options = {"Пән атауы": "name", "Оқытушы": "teacher", "Тапсырма саны": "assignments",
                    "Орындалған жұмыс": "completed", "Орташа баға": "average", "Үлгерім": "progress"}
    sort_label = controls[2].selectbox("Сұрыптау", list(sort_options), key="my-subject-sort")
    direction = controls[3].selectbox("Реті", ["Өсу", "Кему"], key="my-subject-order")
    rows = []
    for subject in subjects:
        teacher_names = ", ".join(subject["teacher_names"]) or "Оқытушы көрсетілмеген"
        progress = subject["progress_percentage"]
        if term and term not in f'{subject["subject_name"]} {teacher_names}'.casefold():
            continue
        if completion == "Аяқталмаған" and progress >= 100:
            continue
        if completion == "Толық орындалған" and progress < 100:
            continue
        rows.append({"Пән": subject["subject_name"], "Оқытушы": teacher_names,
                     "Тапсырма": subject["assignment_count"], "Орындалған": subject["completed_count"],
                     "Орташа балл": subject["average_score"],
                     "Үлгерім, %": progress})
    field = sort_options[sort_label]
    sort_fields = {"name": "Пән", "teacher": "Оқытушы", "assignments": "Тапсырма",
                   "completed": "Орындалған", "average": "Орташа балл", "progress": "Үлгерім, %"}
    sort_column = sort_fields[field]
    rows = sort_null_last(rows, lambda row: row[sort_column].casefold()
                          if isinstance(row[sort_column], str) else row[sort_column],
                          reverse=direction == "Кему")
    st.caption(f"Көрсетілген пәндер: {len(rows)} / {len(subjects)}")
    if rows:
        render_record_cards([{"title": row["Пән"], "id": "",
                              "tags": [f'Орындалуы · {row["Үлгерім, %"]}%',
                                       f'Орташа балл · {row["Орташа балл"] if row["Орташа балл"] is not None else "—"}',
                                       f'Тапсырма · {row["Орындалған"]}/{row["Тапсырма"]}'],
                              "fields": [("Оқытушы", row["Оқытушы"]), ("Орындалған жұмыс", row["Орындалған"]),
                                         ("Тапсырманың жалпы саны", row["Тапсырма"])]} for row in rows])
    else:
        st.info("Іздеу немесе сүзгі шарттарына сәйкес пән табылмады.")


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
        with st.expander("Жаңа тапсырма жариялау"):
            assignment_form(None, groups, subjects)
    rows = api("GET", "/assignments") or []
    previous = {row["assignment_id"]: row for row in (api("GET", "/submissions") or [])} if role == "student" else {}
    submissions = api("GET", "/submissions") or [] if role == "teacher" else []
    controls = st.columns([2, 1.2, 1.2, 1.2, 1])
    term = controls[0].text_input("Тапсырманы немесе сипаттаманы іздеу", key=f"assignment-search-{role}").strip().casefold()
    subject_filter = controls[1].selectbox("Пән", [None, *subjects], format_func=lambda value: subjects.get(value, "Барлық пәндер"), key=f"assignment-subject-{role}")
    if role == "teacher":
        group_filter = controls[2].selectbox("Оқу тобы", [None, *groups], format_func=lambda value: groups.get(value, "Барлық топтар"), key="assignment-group-teacher")
        status_filter = None
    else:
        group_filter = None
        status_options = ["Барлығы", "Тапсыруға болады", "Мерзімі өткен", *STATUS.values()]
        status_filter = controls[2].selectbox("Жұмыс күйі", status_options, key=f"assignment-status-{role}") if role == "student" else None
    sort_options = {"Тапсырма атауы": "title", "Пән": "subject", "Топ": "group", "Тапсыру мерзімі": "deadline"}
    if role == "student":
        sort_options["Жұмыс күйі"] = "status"
        sort_options["Балл"] = "score"
    if role == "teacher":
        sort_options["Жіберілген жұмыс саны"] = "submissions"
    sort_label = controls[3].selectbox("Сұрыптау", list(sort_options), key=f"assignment-sort-{role}")
    direction = controls[4].selectbox("Реті", ["Өсу", "Кему"], key=f"assignment-order-{role}")
    group_names = groups
    filtered = []
    for item in rows:
        row = previous.get(item["id"]) if role == "student" else None
        status_code, status_label, _ = assignment_status(item, row) if role == "student" else (None, "—", None)
        subject_name = subjects.get(item["subject_id"], "Пән көрсетілмеген")
        group_name = group_names.get(item["group_id"], "Топ көрсетілмеген")
        if term and term not in f'{item["title"]} {item["description"]} {subject_name} {group_name}'.casefold():
            continue
        if subject_filter is not None and item["subject_id"] != subject_filter:
            continue
        if group_filter is not None and item["group_id"] != group_filter:
            continue
        if role == "student" and status_filter != "Барлығы" and status_label != status_filter:
            continue
        filtered.append((item, row, status_code, status_label, subject_name, group_name))

    teacher_submissions = {}
    for submission in submissions:
        teacher_submissions[submission["assignment_id"]] = teacher_submissions.get(submission["assignment_id"], 0) + 1
    sort_field = sort_options[sort_label]
    def assignment_sort(entry):
        item, row, _, status_label, subject_name, group_name = entry
        if sort_field == "subject": return subject_name.casefold()
        if sort_field == "group": return group_name.casefold()
        if sort_field == "deadline": return parse_timestamp(item["deadline"])
        if sort_field == "status": return status_label.casefold()
        if sort_field == "score": return row.get("score") if row else None
        if sort_field == "submissions": return teacher_submissions.get(item["id"], 0)
        return item["title"].casefold()
    filtered = sort_null_last(filtered, assignment_sort, reverse=direction == "Кему")
    st.caption(f"Көрсетілген тапсырма: {len(filtered)} / {len(rows)}")
    table_rows = []
    for item, row, _, status_label, subject_name, group_name in filtered:
        tags = [subject_name, group_name, format_deadline(item["deadline"])]
        fields = []
        if role == "student":
            tags.append(status_label)
            fields.extend([("Жұмыс күйі", status_label), ("Балл", row.get("score") if row else "Әзірге қойылмаған")])
        if role == "teacher":
            fields.append(("Жіберілген жұмыс", teacher_submissions.get(item["id"], 0)))
        table_rows.append({"title": item["title"], "id": item["id"], "tags": tags, "fields": fields})
    if table_rows:
        render_record_cards(table_rows)
    if not rows:
        st.info("Әзірге тапсырма жоқ.")
        return
    if not filtered:
        st.info("Іздеу және сүзгі шарттарына сәйкес тапсырма табылмады.")
        return
    by_id = {entry[0]["id"]: entry for entry in filtered}
    selected = st.selectbox("Тапсырма мәліметтері", list(by_id),
                            format_func=lambda identifier: f'{by_id[identifier][0]["title"]} · {by_id[identifier][4]}')
    item, row, code, label, subject_name, group_name = by_id[selected]
    _, _, tone = assignment_status(item, row) if role == "student" else (None, "", "info")
    deadline_label = format_deadline(item["deadline"])
    status_label = label if role == "student" else "Белсенді"
    st.markdown("#### Таңдалған тапсырма")
    with st.container(border=True, key=f"assignment-detail-{role}-{selected}"):
        st.markdown(f'**{item["title"]}**')
        detail = st.columns(4)
        detail[0].caption(f"Пән · {subject_name}")
        detail[1].caption(f"Топ · {group_name}")
        detail[2].caption(f"Мерзім · {deadline_label}")
        detail[3].caption(f"Күйі · {status_label}")
        st.write(item["description"])
        if role == "teacher":
            with st.expander("Тапсырманы өңдеу"):
                assignment_form(item, groups, subjects)
                confirm = st.checkbox("Жоюды растаймын", key=f"confirm_{selected}")
                if st.button("Тапсырманы жою", key=f"delete_{selected}", disabled=not confirm):
                    feedback(api("DELETE", f"/assignments/{selected}"), "Тапсырма жойылды.")
        else:
            if row:
                st.caption(f"Жіберілген файл · {row['filename']}")
                if row.get("comment"):
                    st.info(row["comment"])
                prepare_download(row, f"assignment-{selected}")
            if code == "revision_required" or (not row and tone != "late"):
                with st.form(f"submission_{selected}"):
                    file = st.file_uploader("Жұмыс файлы · 10 МБ дейін", type=["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip", "rar"])
                    if st.form_submit_button("Жұмысты қайта жіберу" if row else "Жұмысты жіберу", type="primary"):
                        if file:
                            feedback(api("POST", f"/submissions/{selected}", files={"file": (file.name, file.getvalue(), file.type)}), "Жұмыс жіберілді.")
                        else:
                            st.warning("Алдымен файлды таңдаңыз.")


def submission_filters(rows, role, key):
    options = {
        "subject_id": {row["subject_id"]: row["subject_name"] for row in rows if row.get("subject_id") is not None},
        "status": STATUS,
    }
    if role == "teacher":
        options["group_id"] = {row["group_id"]: row["group_name"] for row in rows if row.get("group_id") is not None}
        options["student_id"] = {row["student_id"]: row["student_name"] for row in rows if row.get("student_id") is not None}
    labels = {"subject_id": "Пән", "status": "Жұмыс күйі", "group_id": "Топ", "student_id": "Студент"}
    st.text_input("Жұмыс, студент, топ немесе файл бойынша іздеу", key=f"{key}-search")
    columns = st.columns(max(1, len(options)))
    for column, (field, choices) in zip(columns, options.items()):
        value = column.selectbox(labels[field], [None, *choices], key=f"{key}-{field}",
                                 format_func=lambda value, choices=choices: choices.get(value, "Барлығы"))
        if value is not None:
            rows = [row for row in rows if row.get(field) == value]
    term = st.session_state.get(f"{key}-search", "").strip().casefold()
    if term:
        rows = [row for row in rows if term in " ".join([*(str(row.get(field) or "") for field in (
            "id", "title", "subject_name", "student_name", "group_name", "status",
            "filename", "comment", "score", "max_score", "completion", "accuracy",
            "quality", "timeliness", "submitted", "reviewed_at",
        )), status_name(row)]).casefold()]
    sort_fields = {"ID": "id", "Пән": "subject_name", "Тапсырма": "title", "Студент": "student_name",
                   "Топ": "group_name", "Күйі": "status", "Балл": "score", "Файл": "filename",
                   "Жіберілген күні": "submitted", "Пікір": "comment"}
    if key == "journal":
        sort_fields.update({"Ең жоғары балл": "max_score", "Орындалуы, %": "completion",
                           "Тексерілген күні": "reviewed_at"})
    sort_col, direction_col = st.columns([1, 1])
    label = sort_col.selectbox("Сұрыптау", list(sort_fields), key=f"{key}-sort")
    direction = direction_col.selectbox("Реті", ["Өсу ретімен", "Кему ретімен"], key=f"{key}-order")
    field = sort_fields[label]
    def sort_value(row):
        if field == "status":
            return status_name(row).casefold()
        if field == "completion":
            maximum = row.get("max_score") or 100
            return None if row.get("score") is None else 100 * row["score"] / maximum
        value = row.get(field)
        if field in {"submitted", "reviewed_at"}:
            return parse_timestamp(value) if value else None
        if field in {"id", "score", "max_score"}:
            return int(value) if value is not None else None
        if value is None:
            return None
        return str(value).casefold()
    rows = sort_null_last(rows, sort_value, reverse=direction == "Кему ретімен")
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
    all_users = api("GET", "/users") or []
    groups = {row["id"]: row["name"] for row in api("GET", "/catalog/groups") or []}
    group_choices = [None, *groups]

    def format_group(value):
        return groups.get(value, "Топсыз")

    quick = st.columns(4)
    for column, (label, page) in zip(quick, [
        ("＋ Пайдаланушы қосу", "Қосу"), ("Студенттер тізімі", "Студенттер"),
        ("Оқытушылар тізімі", "Оқытушылар"), ("Есеп және талдау", "Есеп"),
    ]):
        if column.button(label, width="stretch", type="primary" if page == "Қосу" else "secondary"):
            if page == "Қосу":
                st.session_state["show_new_user"] = True
            else:
                st.session_state.navigation = page
            st.rerun()

    with st.expander("Жаңа пайдаланушы қосу", expanded=st.session_state.get("show_new_user", False)):
        role = st.selectbox("Рөл", list(ROLE), index=list(ROLE).index(role_filter) if role_filter else 0,
                            format_func=ROLE.get, key="new-user-role")
        with st.form("new-user"):
            name = st.text_input("Аты-жөні")
            email = st.text_input("Электрондық пошта")
            password = st.text_input("Құпиясөз", type="password")
            group = st.selectbox("Оқу тобы", group_choices, format_func=format_group) if role == "student" else None
            left, right = st.columns(2)
            institutional_id = left.text_input("Университеттік тіркеу коды")
            phone = right.text_input("Байланыс телефоны (міндетті емес)")
            faculty = left.text_input("Факультет / кафедра")
            specialty = right.text_input("Мамандығы / пәндік бағыты")
            study_year = st.number_input("Оқу курсы", min_value=1, max_value=7, value=1) if role == "student" else None
            if role == "teacher":
                position = left.text_input("Лауазымы")
                academic_degree = right.text_input("Ғылыми дәрежесі")
                office = left.text_input("Кабинет / жұмыс орны")
            else:
                position = academic_degree = office = None
            if st.form_submit_button("Пайдаланушыны қосу", type="primary"):
                result = api("POST", "/users", json=dict(
                    name=name, email=email, password=password, role=role, group_id=group,
                    institutional_id=institutional_id or None, phone=phone or None,
                    faculty=faculty or None, specialty=specialty or None, study_year=study_year,
                    position=position or None, academic_degree=academic_degree or None, office=office or None,
                ))
                if result:
                    st.session_state["show_new_user"] = False
                    st.success("Тіркелгі құрылды.")
                    st.rerun()
    rows = {row["id"]: row for row in all_users
            if role_filter is None or row["role"] == role_filter}
    st.caption("Тізімдегі жазбалар SQLite дерекқорындағы пайдаланушылармен тікелей байланысты.")
    total_col, match_col = st.columns(2)
    total_col.metric("Дерекқордағы жалпы саны", len(all_users))
    if not rows:
        match_col.metric("Таңдалған санат", 0)
        st.info("Бұл санатта әзірге пайдаланушы жоқ.")
        return

    filters = st.columns([1.5, 1, 1, 1, 1, 1] if role_filter is None else [2, 1.2, 1.2, 1.3, 1.3])
    term = filters[0].text_input("Іздеу", placeholder="Аты, email, ID...").strip().casefold()
    selected_role = role_filter
    if role_filter is None:
        role_choices = [None, *ROLE]
        selected_role = filters[1].selectbox("Рөл бойынша сүзгі", role_choices,
                                             format_func=lambda value: "Барлық рөлдер" if value is None else ROLE[value])
        group_index, activity_index, profile_index, sort_index = 2, 3, 4, 5
    else:
        group_index, activity_index, profile_index, sort_index = 1, 2, 3, 4
    selected_group = filters[group_index].selectbox(
        "Оқу тобы", ["Барлық топтар", *groups],
        format_func=lambda value: value if isinstance(value, str) else format_group(value),
    )
    activity = filters[activity_index].selectbox("Тіркелгі күйі", [None, True, False],
                                    format_func=lambda value: {None: "Барлығы", True: "Белсенді", False: "Өшірілген"}[value])
    if role_filter == "student":
        profile_values = sorted({row.get("study_year") for row in rows.values() if row.get("study_year")})
        profile_filter = filters[profile_index].selectbox("Оқу курсы", [None, *profile_values],
                                               format_func=lambda value: "Барлық курс" if value is None else f"{value}-курс")
        profile_field = "study_year"
    elif role_filter == "teacher":
        profile_values = sorted({row.get("academic_degree") for row in rows.values() if row.get("academic_degree")})
        profile_filter = filters[profile_index].selectbox("Ғылыми дәреже", [None, *profile_values],
                                               format_func=lambda value: "Барлық дәрежелер" if value is None else value)
        profile_field = "academic_degree"
    else:
        profile_values = sorted({row.get("faculty") for row in rows.values() if row.get("faculty")})
        profile_filter = filters[profile_index].selectbox("Факультет / кафедра", [None, *profile_values],
                                               format_func=lambda value: "Барлық бөлімдер" if value is None else value)
        profile_field = "faculty"
    sort_options = {"ID": "id", "Аты-жөні": "name", "Электрондық пошта": "email",
                    "Тіркеу коды": "institutional_id", "Телефон": "phone", "Факультет / кафедра": "faculty",
                    "Мамандығы / пән бағыты": "specialty", "Оқу курсы": "study_year",
                    "Лауазымы": "position", "Ғылыми дәрежесі": "academic_degree", "Кабинет": "office",
                    "Рөл": "role", "Оқу тобы": "group", "Белсенділік күйі": "active"}
    sort_label = filters[sort_index].selectbox("Сұрыптау", list(sort_options))
    direction = st.radio("Реті", ["Өсу ретімен", "Кему ретімен"], horizontal=True,
                         key=f"user-sort-direction-{role_filter or 'all'}")
    keys = []
    for key, row in rows.items():
        group_name = format_group(row["group_id"])
        search_text = " ".join(str(value or "") for value in (
            key, row["name"], row["email"], row.get("institutional_id"), row.get("phone"),
            row.get("faculty"), row.get("specialty"), row.get("study_year"), row.get("position"),
            row.get("academic_degree"), row.get("office"), ROLE[row["role"]], group_name,
            "Белсенді" if row["active"] else "Өшірілген",
        )).casefold()
        if term and term not in search_text:
            continue
        if role_filter is None and selected_role and row["role"] != selected_role:
            continue
        if selected_group != "Барлық топтар" and row["group_id"] != selected_group:
            continue
        if activity is not None and row["active"] != activity:
            continue
        if profile_filter is not None and row.get(profile_field) != profile_filter:
            continue
        keys.append(key)
    sort_key = sort_options[sort_label]
    def sort_value(key):
        row = rows[key]
        if sort_key == "role":
            return ROLE[row["role"]].casefold()
        if sort_key == "group":
            return format_group(row["group_id"]).casefold()
        value = row.get(sort_key)
        if sort_key == "active":
            return int(bool(value))
        if sort_key in {"id", "study_year"}:
            return int(value) if value is not None else None
        return value.casefold() if isinstance(value, str) else value
    keys = sort_null_last(keys, sort_value, reverse=direction == "Кему ретімен")
    match_col.metric("Сүзгіден өткен жазба", len(keys))
    if keys:
        table_rows = []
        for key in keys:
            row = rows[key]
            row_fields = [
                ("Email", row["email"]), ("Тіркеу коды", row.get("institutional_id")),
                ("Телефон", row.get("phone")), ("Факультет / кафедра", row.get("faculty")),
                ("Мамандығы / пәндік бағыты", row.get("specialty")),
            ]
            if row["role"] == "student":
                row_fields.extend([("Оқу курсы", f'{row["study_year"]}-курс' if row.get("study_year") else "—"),
                                   ("Оқу тобы", format_group(row["group_id"]))])
            if row["role"] == "teacher":
                row_fields.extend([("Лауазымы", row.get("position")), ("Ғылыми дәрежесі", row.get("academic_degree")),
                                   ("Кабинет / жұмыс орны", row.get("office"))])
            table_rows.append({"title": row["name"], "id": key,
                               "tags": [ROLE[row["role"]], format_group(row["group_id"]),
                                        "Белсенді" if row["active"] else "Өшірілген"],
                               "fields": row_fields})
        render_record_cards(table_rows)
    if not keys:
        st.info("Пайдаланушы табылмады.")
        return
    selected = st.selectbox("Пайдаланушы", keys, format_func=lambda key: f'{rows[key]["name"]} / {rows[key]["email"]}')
    row = rows[selected]
    role = st.selectbox("Рөл", list(ROLE), index=list(ROLE).index(row["role"]),
                        format_func=ROLE.get, key=f"edit-user-role-{selected}")
    with st.form(f"user_{selected}"):
        name = st.text_input("Аты-жөні", row["name"])
        group = st.selectbox("Оқу тобы", group_choices, index=group_choices.index(row["group_id"]),
                             format_func=format_group) if role == "student" else None
        left, right = st.columns(2)
        institutional_id = left.text_input("Университеттік тіркеу коды", row.get("institutional_id") or "")
        phone = right.text_input("Байланыс телефоны", row.get("phone") or "")
        faculty = left.text_input("Факультет / кафедра", row.get("faculty") or "")
        specialty = right.text_input("Мамандығы / пәндік бағыты", row.get("specialty") or "")
        study_year = st.number_input("Оқу курсы", min_value=1, max_value=7,
                                     value=max(1, min(7, row.get("study_year") or 1))) if role == "student" else None
        if role == "teacher":
            position = left.text_input("Лауазымы", row.get("position") or "")
            academic_degree = right.text_input("Ғылыми дәрежесі", row.get("academic_degree") or "")
            office = left.text_input("Кабинет / жұмыс орны", row.get("office") or "")
        else:
            position = academic_degree = office = None
        active = st.checkbox("Белсенді тіркелгі", value=row["active"])
        if st.form_submit_button("Өзгерісті сақтау", type="primary"):
            payload = dict(name=name, role=role, group_id=group, active=active,
                           institutional_id=institutional_id or None, phone=phone or None,
                           faculty=faculty or None, specialty=specialty or None, study_year=study_year,
                           position=position or None, academic_degree=academic_degree or None, office=office or None)
            feedback(api("PUT", f"/users/{selected}", json=payload), "Профиль жаңартылды.")

    confirmed = st.checkbox("Тіркелгіні жоюды растаймын", key=f"remove_user_{selected}")
    if st.button("Тіркелгіні жою", disabled=not confirmed):
        feedback(api("DELETE", f"/users/{selected}"), "Тіркелгі жойылды.")


def catalog(kind):
    path = f"/catalog/{kind}"
    catalog_rows = api("GET", path) or []
    choices = {row["id"]: row["name"] for row in catalog_rows}
    catalog_groups = api("GET", "/catalog/groups") or []
    catalog_group_names = {row["id"]: row["name"] for row in catalog_groups}
    users = api("GET", "/users") or []
    assignments_data = api("GET", "/assignments") or []
    student_counts = {}
    group_assignments = {}
    group_teachers = {}
    for user in users:
        if user["role"] == "student" and user.get("group_id") is not None:
            student_counts[user["group_id"]] = student_counts.get(user["group_id"], 0) + 1
    for item in assignments_data:
        group_assignments.setdefault(item["group_id"], []).append(item)
        group_teachers.setdefault(item["group_id"], set()).add(item["teacher_id"])
    teacher_names = {user["id"]: user["name"] for user in users if user["role"] == "teacher"}
    if kind == "groups":
        records = [{"id": item["id"], "name": item["name"],
                    "students": student_counts.get(item["id"], 0),
                    "assignments": len(group_assignments.get(item["id"], [])),
                    "teachers": len(group_teachers.get(item["id"], set()))} for item in catalog_rows]
        banner("Академиялық топтар", "Оқу кеңістігі · топтар мен олардың оқу жүктемесі")
        with st.expander("Жаңа оқу тобын қосу", expanded=st.session_state.get("show-new-groups", False)):
            with st.form("new-group-form"):
                name = st.text_input("Топ коды", placeholder="Мысалы, АқЖ-26")
                if st.form_submit_button("Топты сақтау", type="primary"):
                    feedback(api("POST", path, json={"name": name}), "Оқу тобы қосылды.")
        controls = st.columns([2, 1.45, 1.45, 1.2, 1])
        term = controls[0].text_input("Топ іздеу", key="group-catalog-search").strip().casefold()
        filter_choice = controls[1].selectbox("Құрамы", ["Барлығы", "Студенті бар", "Студенті жоқ", "Тапсырмасы бар", "Тапсырмасы жоқ"], key="group-catalog-filter")
        teacher_choices = sorted({teacher_id for group in group_teachers.values() for teacher_id in group})
        teacher_filter = controls[2].selectbox("Оқытушы", [None, *teacher_choices],
                                               format_func=lambda value: "Барлық оқытушылар" if value is None else teacher_names.get(value, "Оқытушы"),
                                               key="group-catalog-teacher")
        sort_options = {"Топ коды": "name", "Студент саны": "students", "Тапсырма саны": "assignments",
                        "Оқытушы саны": "teachers", "Оқытушы аты": "teacher_names", "ID": "id"}
        sort_label = controls[3].selectbox("Сұрыптау", list(sort_options), key="group-catalog-sort")
        direction = controls[4].selectbox("Реті", ["Өсу", "Кему"], key="group-catalog-order")
        if term:
            records = [row for row in records if term in row["name"].casefold() or term in str(row["id"])
                       or any(term in teacher_names.get(teacher_id, "").casefold()
                              for teacher_id in group_teachers.get(row["id"], set()))]
        if teacher_filter is not None:
            records = [row for row in records if teacher_filter in group_teachers.get(row["id"], set())]
        if filter_choice == "Студенті бар": records = [row for row in records if row["students"] > 0]
        if filter_choice == "Студенті жоқ": records = [row for row in records if row["students"] == 0]
        if filter_choice == "Тапсырмасы бар": records = [row for row in records if row["assignments"] > 0]
        if filter_choice == "Тапсырмасы жоқ": records = [row for row in records if row["assignments"] == 0]
        key = sort_options[sort_label]
        def group_sort_value(row):
            if key == "teacher_names":
                names = ", ".join(sorted(teacher_names.get(teacher_id, "")
                                         for teacher_id in group_teachers.get(row["id"], set())))
                return names.casefold() or None
            value = row[key]
            return value.casefold() if isinstance(value, str) else value
        records = sort_null_last(records, group_sort_value, reverse=direction == "Кему")
        metric_cols = st.columns(3)
        metric_cols[0].metric("Оқу топтары", len(catalog_rows))
        metric_cols[1].metric("Студенттер", sum(student_counts.values()))
        metric_cols[2].metric("Белсенді оқу топтары", sum(bool(group_assignments.get(row["id"])) for row in catalog_rows))
        table_rows = [{"title": row["name"], "id": row["id"],
                       "tags": [f'Студенттер · {row["students"]}', f'Тапсырмалар · {row["assignments"]}',
                                f'Оқытушылар · {row["teachers"]}'],
                       "fields": [("Оқытушы құрамы", ", ".join(sorted(teacher_names.get(teacher_id, "")
                                                                          for teacher_id in group_teachers.get(row["id"], set()))) or "Әзірге байланыстырылмаған")]
                       } for row in records]
        st.caption(f"Көрсетілген оқу тобы: {len(records)} / {len(catalog_rows)}")
        if table_rows:
            render_record_cards(table_rows)
        else:
            st.info("Сүзгіге сәйкес оқу тобы табылмады. Жоғарыдағы батырма арқылы жаңа топ қоса аласыз.")
    else:
        subjects = {row["id"]: row["name"] for row in catalog_rows}
        subject_assignments = {subject_id: [] for subject_id in subjects}
        for item in assignments_data:
            subject_assignments.setdefault(item["subject_id"], []).append(item)
        records = []
        for item in catalog_rows:
            related = subject_assignments.get(item["id"], [])
            records.append({"id": item["id"], "name": item["name"], "assignments": len(related),
                            "groups": len({entry["group_id"] for entry in related}),
                            "teachers": sorted({teacher_names.get(entry["teacher_id"], "") for entry in related if entry["teacher_id"] in teacher_names})})
        banner("Пәндер", "Оқу кеңістігі · пәндер, оқытушылар және тапсырмалар")
        with st.expander("Жаңа пән қосу", expanded=st.session_state.get("show-new-subjects", False)):
            with st.form("new-subject-form"):
                name = st.text_input("Пән атауы", placeholder="Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы")
                if st.form_submit_button("Пәнді сақтау", type="primary"):
                    feedback(api("POST", path, json={"name": name}), "Пән қосылды.")
        filters = st.columns([2, 1.4, 1.4, 1.2, 1])
        term = filters[0].text_input("Пән немесе оқытушы іздеу", key="subject-catalog-search").strip().casefold()
        group_filter = filters[1].selectbox("Оқу тобы", [None, *sorted(catalog_group_names)],
                                            format_func=lambda value: "Барлық топтар" if value is None else catalog_group_names.get(value, str(value)),
                                            key="subject-catalog-group")
        teacher_filter = filters[2].selectbox("Оқытушы", [None, *sorted(teacher_names)],
                                              format_func=lambda value: "Барлық оқытушылар" if value is None else teacher_names.get(value, "Оқытушы"),
                                              key="subject-catalog-teacher")
        load_filter = filters[3].selectbox("Жүктеме", ["Барлығы", "Тапсырмасы бар", "Тапсырмасы жоқ"], key="subject-catalog-load")
        sort_options = {"Пән атауы": "name", "Тапсырма саны": "assignments", "Қамтылған топтар": "groups", "Оқытушылар": "teachers", "ID": "id"}
        sort_label = filters[4].selectbox("Сұрыптау", list(sort_options), key="subject-catalog-sort")
        order = st.selectbox("Реті", ["Өсу", "Кему"], key="subject-catalog-order")
        if term:
            records = [row for row in records if term in (row["name"] + " " + " ".join(row["teachers"])).casefold()]
        if group_filter is not None:
            records = [row for row in records if any(entry["group_id"] == group_filter for entry in subject_assignments.get(row["id"], []))]
        if teacher_filter is not None:
            selected_teacher = teacher_names.get(teacher_filter, "")
            records = [row for row in records if selected_teacher in row["teachers"]]
        if load_filter == "Тапсырмасы бар": records = [row for row in records if row["assignments"] > 0]
        if load_filter == "Тапсырмасы жоқ": records = [row for row in records if row["assignments"] == 0]
        key = sort_options[sort_label]
        def subject_sort_value(row):
            value = row[key]
            if isinstance(value, list):
                return ", ".join(value).casefold() or None
            return value.casefold() if isinstance(value, str) else value
        records = sort_null_last(records, subject_sort_value, reverse=order == "Кему")
        metrics = st.columns(3)
        metrics[0].metric("Пәндер", len(catalog_rows))
        metrics[1].metric("Тапсырмалар", sum(len(rows) for rows in subject_assignments.values()))
        metrics[2].metric("Оқытушылар", len(teacher_names))
        table_rows = [{"title": row["name"], "id": row["id"],
                       "tags": [f'Тапсырмалар · {row["assignments"]}', f'Оқу топтары · {row["groups"]}',
                                f'Оқытушылар · {len(row["teachers"])}'],
                       "fields": [("Оқытушылар құрамы", ", ".join(row["teachers"]) or "Әзірге байланыстырылмаған")]}
                      for row in records]
        st.caption(f"Көрсетілген пән: {len(records)} / {len(catalog_rows)}")
        if table_rows:
            render_record_cards(table_rows)
        else:
            st.info("Сүзгіге сәйкес пән табылмады. Жоғарыдағы батырма арқылы пән қоса аласыз.")
    if choices:
        st.markdown("#### Жазбаны өңдеу")
        selected = st.selectbox("Өңделетін жазба", [None, *choices], format_func=lambda key: "Жазбаны таңдаңыз" if key is None else choices[key], key=f"edit-catalog-{kind}")
        if selected is not None:
            with st.form(f"edit-{kind}-{selected}"):
                name = st.text_input("Атауы", choices[selected])
                if st.form_submit_button("Өзгерісті сақтау", type="primary"):
                    feedback(api("PUT", f"{path}/{selected}", json={"name": name}), "Жазба жаңартылды.")
            confirm = st.checkbox("Жоюды растаймын", key=f"remove-catalog-{kind}-{selected}")
            if st.button("Жазбаны жою", disabled=not confirm, key=f"remove-catalog-button-{kind}-{selected}"):
                feedback(api("DELETE", f"{path}/{selected}"), "Жазба жойылды.")


def admin_report():
    users = api("GET", "/users") or []
    groups = api("GET", "/catalog/groups") or []
    subjects = api("GET", "/catalog/subjects") or []
    assignments_data = api("GET", "/assignments") or []
    submissions_data = api("GET", "/submissions") or []
    students = [row for row in users if row["role"] == "student"]
    teachers = [row for row in users if row["role"] == "teacher"]
    banner("Жүйенің толық есебі", "Әкімшілік талдау · дерекқордан жаңартылды")
    st.write("Есеп теориялық негізді, жүйедегі нақты әрекеттерді, тіркелген көрсеткіштерді және соңғы жергілікті сынақ нәтижесін біріктіреді.")
    metrics = st.columns(7)
    for col, title, value in zip(metrics, ["Студенттер", "Оқытушылар", "Пайдаланушылар", "Топтар", "Пәндер", "Тапсырмалар", "Жіберілген жұмыс"],
                                [len(students), len(teachers), len(users), len(groups), len(subjects), len(assignments_data), len(submissions_data)]):
        col.metric(title, value)
    st.subheader("Теория: жүйе мен деректер ағыны")
    st.write("Браузердегі Streamlit интерфейсі іздеу, сүзу және сұрыптау параметрлерін жинайды. Requests кітапханасы оларды HTTP арқылы FastAPI серверіне жібереді. Сервер рөлді тексеріп, SQLModel көмегімен SQLite дерекқорын оқиды немесе өзгертеді. Әкімші тек өзінің рөліне рұқсат етілген пайдаланушы жазбаларын басқарады.")
    st.code("[Streamlit интерфейсі] -- HTTP сұрауы --> [FastAPI] -- SQLModel --> [SQLite]\n[Streamlit интерфейсі] <-- JSON жауабы -- [FastAPI] <-- оқу/жазу -- [SQLite]", language="text")
    st.subheader("Орындаған әрекеттер")
    st.markdown("""
    1. Профильдерге тіркеу коды, телефон, факультет, мамандық/пән бағыты, оқу курсы, лауазым, ғылыми дәреже және кабинет өрістері қосылды.
    2. Көрсетілген барлық бағанды ID-ден белсенділік күйіне дейін өсу не кему ретімен сұрыптауға болады.
    3. Іздеу профильдің барлық өрісін қамтиды; рөл, оқу тобы және белсенділік жеке сүзгілермен бөлінеді.
    4. Жалпы және сүзгіден өткен жазбалар саны экранда қатар көрсетіледі.
    5. Студенттер мен оқытушылардың демонстрациялық тіркелгілері SQLite дерекқорына қайталанбайтындай енгізілді.
    """)
    st.subheader("Студенттерді оқу топтары бойынша бөлу")
    group_rows = []
    for group in groups:
        members = [row for row in students if row["group_id"] == group["id"]]
        group_rows.append({"Оқу тобы": group["name"], "Студент саны": len(members)})
    if group_rows:
        distribution = px.bar(group_rows, x="Оқу тобы", y="Студент саны", text="Студент саны",
                              color_discrete_sequence=["#6450f5"])
        distribution.update_layout(height=330, margin=dict(t=20, b=35, l=20, r=20), showlegend=False)
        st.plotly_chart(distribution, width="stretch")
        render_record_cards([{"title": row["Оқу тобы"], "tags": [f'Студент саны · {row["Студент саны"]}']}
                             for row in group_rows])
    st.subheader("Тест нәтижелері")
    reports = Path(__file__).resolve().parents[2] / "reports" / "final"
    checks_path = reports / "desktop-update-checks.json"
    if checks_path.is_file():
        try:
            checks = json.loads(checks_path.read_text(encoding="utf-8"))
            check_rows = [
                ("Python синтаксисі", "compileall"), ("SQLite схемасын жаңарту", "sqlite_migration"),
                ("Студент және оқытушы профилі", "profile_data"),
                ("Профильді құру және өзгерту", "profile_routes"),
                ("Төрт әкімшілік батырма жоғарғы қатарда", "navigation_top"),
                ("SQLite seed қайталанбауы", "seed_idempotent"),
                ("Осы жаңартуға арналған pytest", "pytest_current"),
            ]
            render_record_cards([{"title": label, "tags": ["Сәтті" if checks.get(key) else
                                     ("Орындалмады" if key == "pytest_current" else "Өткен жоқ")]}
                                 for label, key in check_rows])
            if not checks.get("pytest_current"):
                st.caption(checks.get("pytest_note", "Толық pytest сынағы орындалмады."))
        except (OSError, json.JSONDecodeError):
            st.info("Ағымдағы тексеріс файлын оқу мүмкін болмады.")
    report = reports / "desktop-update-junit.xml"
    report_label = "Осы интерфейс жаңартуы"
    if not report.is_file():
        report = reports / "review-environment-junit.xml"
        report_label = "Бұрын орындалған жоба сынағы"
    if report.is_file():
        try:
            root = ET.parse(report).getroot()
            suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
            totals = {name: sum(int(float(suite.get(name, 0))) for suite in suites)
                      for name in ("tests", "failures", "errors", "skipped")}
            render_record_cards([{"title": report_label, "tags": ["pytest тексерістері",
                                    "Сәтті" if totals["failures"] + totals["errors"] == 0 else "Қате бар"],
                                  "fields": [(label, totals[label]) for label in ("tests", "failures", "errors", "skipped")] }])
        except (ET.ParseError, OSError, ValueError):
            st.info("Сынақтың машина оқитын есебін ашу мүмкін болмады.")
    else:
        st.info("pytest нәтижесі әлі жасалмаған.")
    docx_path = Path(__file__).resolve().parents[2] / "docs" / "Lab_08_Report.docx"
    if docx_path.is_file():
        st.download_button("Қазақ тіліндегі толық Word есебін жүктеу", docx_path.read_bytes(),
                           file_name="StudySubmit_Lab08_Report_KZ.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           type="primary")


def role_permissions():
    st.subheader("Рөлдер және қолжетімділік")
    render_record_cards([
        {"title": "Студент", "tags": ["Өз тобы"], "fields": [("Қолжетімді әрекеттер", "Тапсырмаларды орындау, жұмыстарды жіберу және өз бағаларын қарау.")]},
        {"title": "Оқытушы", "tags": ["Өзіне бекітілген топтар"], "fields": [("Қолжетімді әрекеттер", "Тапсырма жариялау, жіберілген жұмыстарды тексеру және критерий бойынша бағалау.")]},
        {"title": "Әкімші", "tags": ["Жүйені басқару"], "fields": [("Қолжетімді әрекеттер", "Пайдаланушылар, оқу топтары, пәндер, қауіпсіздік журналы және жүйе күйі.")]},
    ])
    st.caption("Пайдаланушының рөлін өзгерту үшін «Пайдаланушылар» бөлімін ашыңыз.")


def audit_log():
    rows = api("GET", "/audit") or []
    choices = {row["event"]: AUDIT.get(row["event"], row["event"]) for row in rows}
    controls = st.columns([2, 1.2, 1.2, 1.2])
    term = controls[0].text_input("Әрекет, пайдаланушы немесе уақыт бойынша іздеу").strip().casefold()
    event = controls[1].selectbox("Әрекет", [None, *choices],
                                  format_func=lambda item: choices.get(item, "Барлық әрекет"))
    sort_fields = {"Уақыты": "timestamp", "Әрекет атауы": "event", "Пайдаланушы №": "actor_id"}
    sort_label = controls[2].selectbox("Сұрыптау", list(sort_fields))
    direction = controls[3].selectbox("Реті", ["Өсу ретімен", "Кему ретімен"])
    matching = [row for row in rows if (event is None or row["event"] == event)
                and (not term or term in " ".join((str(row.get("actor_id") or ""),
                                                    choices[row["event"]],
                                                    str(row.get("timestamp") or ""))).casefold())]
    field = sort_fields[sort_label]
    records = sort_null_last(matching, lambda row: (
        parse_timestamp(row[field]) if field == "timestamp" and row.get(field) else
        choices[row[field]].casefold() if field == "event" else row.get(field)),
        reverse=direction == "Кему ретімен")
    if records:
        render_record_cards([{"title": choices[row["event"]], "id": row.get("actor_id"),
                              "tags": [format_deadline(row.get("timestamp"))]} for row in records])
    else:
        st.info("Сүзгіге сәйкес журнал жазбасы жоқ.")


@st.fragment(run_every="30s")
def activity_panel(user, pages):
    notifications = api("GET", "/notifications", params={"limit": 5}) or []
    history = api("GET", "/activity/history", params={"limit": 6}) or []
    unread = [item for item in notifications if item.get("read_at") is None]
    with st.container(key="right-activity"):
        st.markdown("#### Хабарландырулар")
        st.caption(f"Жаңа хабарлама · {len(unread)}")
        if unread and st.button("Барлығын оқылды деп белгілеу", key="read-all-notifications", width="stretch"):
            if api("POST", "/notifications/read-all"):
                st.rerun()
        if notifications:
            for item in notifications:
                with st.container(border=True):
                    if item.get("read_at") is None:
                        st.markdown(f'**{html.escape(item["title"])}**')
                        st.caption("Жаңа")
                    else:
                        st.markdown(f'**{html.escape(item["title"])}**')
                    st.text(item["message"])
                    st.caption(format_deadline(item["created_at"]))
                    if st.button("Ашу", key=f'open-notification-{item["id"]}', width="stretch"):
                        if item.get("read_at") is None:
                            api("POST", f'/notifications/{item["id"]}/read')
                        destination = item.get("target_page")
                        st.session_state.navigation = destination if destination in pages else "Шолу"
                        st.rerun()
        else:
            st.info("Жаңа хабарландыру жоқ. Жаңа тапсырма немесе жұмыс пайда болғанда осында көрінеді.")

        st.divider()
        st.markdown("#### Кіру тарихы")
        if history:
            labels = {"login": "Жүйеге кірдіңіз", "logout": "Жүйеден шықтыңыз"}
            for entry in history:
                label = labels.get(entry["event"], entry["event"])
                with st.container(border=True):
                    st.markdown(f"**{label}**")
                    st.caption(format_deadline(entry["timestamp"]))
        else:
            st.caption("Әзірге кіру оқиғасы жоқ.")


def navigation(user):
    role = user["role"]
    role_pages = {
        "student": ["Шолу", "Менің пәндерім", "Тапсырмалар", "Бағалар журналы", "Жіберілген жұмыстар"],
        "teacher": ["Шолу", "Тапсырмалар", "Жіберілген жұмыстар", "Бағалар журналы"],
        "admin": ["Шолу", "Пайдаланушылар", "Студенттер", "Оқытушылар", "Есеп", "Академиялық топтар", "Пәндер",
                  "Рөлдер және қолжетімділік", "Қауіпсіздік журналы", "Жүйенің күйі", "Тестілеуді басқару орталығы"],
    }[role]
    current = st.session_state.get("navigation", "Шолу")
    if current not in role_pages:
        current = "Шолу"
        st.session_state.navigation = current
    with st.container(key="app-topbar"):
        account, role_label, exit_column = st.columns([2, 1.5, .7])
        account.html(brand(link=False))
        role_label.markdown(f'**{html.escape(user["name"])}** · {ROLE[role]}')
        if exit_column.button("Шығу", key="top-logout", width="stretch"):
            if api("DELETE", "/auth/session"):
                st.session_state.clear()
                st.rerun()
    if role == "admin":
        page_groups = [
            ("Оқу кеңістігі", role_pages[:4]),
            ("Деректерді басқару", role_pages[4:7]),
            ("Әкімшілік құралдар", role_pages[7:]),
        ]
    else:
        page_groups = [("Оқу бөлімдері", role_pages)]
    with st.container(key="primary-navigation"):
        for group_index, (title, pages) in enumerate(page_groups):
            if role == "admin" or group_index:
                st.markdown(f'<p class="ss-nav-label">{html.escape(title)}</p>', unsafe_allow_html=True)
            for start in range(0, len(pages), 5):
                page_chunk = pages[start:start + 5]
                columns = st.columns(len(page_chunk))
                for column, page in zip(columns, page_chunk):
                    if column.button(page, key=f"nav-{page}", type="primary" if current == page else "secondary",
                                     width="stretch"):
                        st.session_state.navigation = page
                        st.rerun()
    return current


def main():
    st.set_page_config(page_title="StudySubmit", layout="wide", initial_sidebar_state="collapsed")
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
    if notice := st.session_state.pop("notice", None):
        st.success(notice)
    role_pages = {
        "student": ["Шолу", "Менің пәндерім", "Тапсырмалар", "Бағалар журналы", "Жіберілген жұмыстар"],
        "teacher": ["Шолу", "Тапсырмалар", "Жіберілген жұмыстар", "Бағалар журналы"],
        "admin": ["Шолу", "Пайдаланушылар", "Студенттер", "Оқытушылар", "Есеп", "Академиялық топтар", "Пәндер",
                  "Рөлдер және қолжетімділік", "Қауіпсіздік журналы", "Жүйенің күйі", "Тестілеуді басқару орталығы"],
    }[role]
    content, activity = st.columns([3.2, 1.05], gap="large")
    with content:
        if page != "Шолу":
            banner(page, ROLE[role])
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
        elif page == "Есеп":
            admin_report()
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
    with activity:
        activity_panel(user, role_pages)


main()
