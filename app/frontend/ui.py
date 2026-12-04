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
from app.frontend.components.landing import ASSETS, landing
from app.frontend.components.testing import center

API = os.getenv("STUDYSUBMIT_API", "http://127.0.0.1:8000")
LOCAL = ZoneInfo("Asia/Almaty")
ROLE = {"student": "Студент", "teacher": "Оқытушы", "admin": "Әкімші"}
METRICS = {
    "assignments": "Тапсырмалар", "submissions": "Жіберілген жұмыстар", "pending": "Тексеруде",
    "active": "Белсенді тапсырмалар", "due_soon": "Осы аптада", "average": "Орташа баға",
    "students": "Студенттер", "users": "Пайдаланушылар", "teachers": "Оқытушылар",
}
AUDIT = {
    "account_registered": "Тіркелу", "account_created": "Тіркелгі құрылды", "account_deleted": "Тіркелгі жойылды",
    "account_updated": "Профиль жаңартылды", "login_denied": "Кіру қабылданбады",
    "login": "Кіру", "logout": "Шығу", "assignment_created": "Тапсырма құрылды",
    "assignment_updated": "Тапсырма жаңартылды", "assignment_deleted": "Тапсырма жойылды",
    "submission_created": "Жұмыс жіберілді", "submission_graded": "Баға қойылды",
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
        st.error(result.json().get("detail", "Сұрауды орындау мүмкін болмады.") if "json" in result.headers.get("Content-Type", "") else "Сервер сұрауды қабылдамады.")
    return None


def banner(title, text):
    st.html(f'<section class="ss-banner"><p class="ss-kicker">{html.escape(text)}</p><h1>{html.escape(title)}</h1></section>')


def access(register):
    st.html('<a href="/" target="_self" class="ss-brand"><span class="ss-mark">S</span> StudySubmit</a>')
    banner("Тіркелу" if register else "Жүйеге кіру", "StudySubmit")
    groups = {item["id"]: item["name"] for item in (api("GET", "/auth/groups") or [])} if register else {}
    if register and not groups:
        st.info("Тіркелу үшін әкімші оқу тобын қосуы керек.")
        return
    with st.form("auth"):
        if register:
            name = st.text_input("Аты-жөніңіз")
            group = st.selectbox("Оқу тобы", groups, format_func=groups.get)
        email = st.text_input("Электрондық пошта")
        password = st.text_input("Құпиясөз", type="password", help="Кемінде 12 таңба" if register else None)
        if st.form_submit_button("Тіркелу" if register else "Кіру", type="primary"):
            payload = {"email": email, "password": password}
            if register and not api("POST", "/auth/register", json={**payload, "name": name, "group_id": group}):
                return
            result = api("POST", "/auth/login", json=payload)
            if result:
                st.session_state.token = result["access_token"]
                st.session_state.user = result["user"]
                st.query_params.clear()
                st.rerun()
    if register:
        st.html('<a href="?view=login" target="_self">Тіркелгіңіз бар ма? Кіру</a>')
    else:
        st.html('<a href="?view=register" target="_self">Жаңа тіркелгі ашу</a>')


def format_deadline(value):
    return datetime.fromisoformat(value).astimezone(LOCAL).strftime("%d.%m.%Y %H:%M")


def dashboard(role):
    summary = api("GET", "/dashboard") or {}
    keys = {
        "student": ["assignments", "submissions", "due_soon", "average"],
        "teacher": ["students", "active", "pending", "average"],
        "admin": ["users", "teachers", "students", "assignments", "submissions"],
    }[role]
    for column, key in zip(st.columns(len(keys)), keys):
        value = summary.get(key)
        column.metric(METRICS[key], value if value is not None else "—")
    if role == "admin":
        status = api("GET", "/health", silent=True)
        st.success("Жүйе жұмыс істеп тұр") if status else st.warning("Қызметтің күйі белгісіз")
        return
    assignments_data = api("GET", "/assignments") or []
    submissions_data = api("GET", "/submissions") or []
    chart, dates = st.columns([1.25, 1])
    with chart:
        st.subheader("Үлгерім" if role == "student" else "Жұмыстардың орындалуы")
        if role == "student":
            scores = [{"Тапсырма": row["title"], "Баға": row["score"]} for row in reversed(submissions_data) if row["score"] is not None]
            if scores:
                st.plotly_chart(px.line(scores, x="Тапсырма", y="Баға", markers=True, range_y=[0, 105]), width="stretch")
            else:
                st.info("Бағалар жарияланғаннан кейін график осында шығады.")
        elif submissions_data:
            series = [{"Тапсырма": row["title"], "Күйі": "Тексерілді" if row["score"] is not None else "Тексеруде"} for row in submissions_data]
            chart = px.histogram(series, x="Тапсырма", color="Күйі", color_discrete_sequence=["#3457ff", "#9b84fc"])
            chart.update_yaxes(title_text="Жұмыс саны", dtick=1)
            st.plotly_chart(chart, width="stretch")
        else:
            st.info("Жұмыстар әлі жіберілмеді.")
    with dates:
        st.subheader("Мерзім күнтізбесі")
        upcoming = [row for row in assignments_data if datetime.fromisoformat(row["deadline"]) > datetime.now(timezone.utc)]
        day = st.date_input("Күнтізбедегі күн", value=datetime.fromisoformat(upcoming[0]["deadline"]).astimezone(LOCAL).date() if upcoming else date.today())
        matches = [row for row in upcoming if datetime.fromisoformat(row["deadline"]).astimezone(LOCAL).date() == day]
        for row in matches:
            st.write(row["title"], format_deadline(row["deadline"]))
        if not matches:
            st.caption("Осы күнге жоспарланған мерзім жоқ.")
    st.subheader("Соңғы жіберілген жұмыстар")
    show_table(submissions_data[:5])


def show_table(rows):
    if rows:
        st.dataframe([{"Тапсырма": row["title"], "Файл": row["filename"], "Баға": str(row["score"]) if row["score"] is not None else "—",
                       "Күйі": "Тексерілді" if row["score"] is not None else "Тексеруде",
                       "Пікір": row["comment"] or "—"} for row in rows], hide_index=True, width="stretch")
    else:
        st.info("Әзірге жұмыс жіберілген жоқ.")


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
    already = {row["assignment_id"] for row in api("GET", "/submissions") or []} if role == "student" else set()
    if not rows:
        st.info("Сүзгіге сәйкес тапсырма табылмады.")
    for item in rows:
        identifier = item["id"]
        with st.expander(f'{item["title"]}  /  {subjects.get(item["subject_id"], "Пән")}'):
            st.text(item["description"])
            st.caption(f'Мерзімі {format_deadline(item["deadline"])}')
            if role == "student":
                if identifier in already:
                    st.success("Жұмыс жіберілді")
                elif datetime.fromisoformat(item["deadline"]) <= datetime.now(timezone.utc):
                    st.warning("Тапсыру мерзімі аяқталды.")
                else:
                    with st.form(f"submission_{identifier}"):
                        file = st.file_uploader("Жұмыс файлы (10 МБ дейін)", type=["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip", "rar"])
                        if st.form_submit_button("Жұмысты жіберу", type="primary"):
                            if file:
                                feedback(api("POST", f"/submissions/{identifier}", files={"file": (file.name, file.getvalue(), file.type)}),
                                         "Жұмыс жіберілді.")
                            else:
                                st.warning("Файлды таңдаңыз.")
            if role == "teacher":
                assignment_form(item, groups, subjects)
                confirm = st.checkbox("Тапсырманы жоюды растаймын", key=f"confirm_{identifier}")
                if st.button("Тапсырманы жою", key=f"delete_{identifier}", disabled=not confirm):
                    feedback(api("DELETE", f"/assignments/{identifier}"), "Тапсырма жойылды.")


def submissions(role):
    rows = api("GET", "/submissions") or []
    status = st.selectbox("Жұмыс күйі", ["Барлығы", "Тексеруде", "Тексерілді"])
    if status != "Барлығы":
        rows = [row for row in rows if (row["score"] is not None) == (status == "Тексерілді")]
    show_table(rows)
    lookup = {row["id"]: row for row in rows}
    if not rows:
        return
    choice = st.selectbox("Жіберілген жұмысты таңдаңыз", list(lookup), format_func=lambda i: f'{lookup[i]["title"]} / {lookup[i]["filename"]} (№{i})')
    row = lookup[choice]
    if st.button("Файлды дайындау"):
        content = api("GET", f"/submissions/{choice}/file", binary=True)
        if content is not None:
            st.download_button("Файлды жүктеу", content, file_name=row["filename"])
    if role == "teacher":
        with st.form(f"grade_{choice}"):
            score = st.number_input("Баға", min_value=0, max_value=100, value=row["score"] or 0)
            comment = st.text_area("Оқытушы пікірі", value=row["comment"] or "")
            if st.form_submit_button("Бағаны сақтау", type="primary"):
                feedback(api("PUT", f"/submissions/{choice}/grade", json={"score": score, "comment": comment}), "Баға сақталды.")


def manage_users():
    rows = {row["id"]: row for row in api("GET", "/users") or []}
    groups = {row["id"]: row["name"] for row in api("GET", "/catalog/groups") or []}
    group_choices = [None, *groups]

    def format_group(value):
        return groups.get(value, "Топсыз")

    with st.expander("Жаңа пайдаланушы қосу"):
        with st.form("new-user"):
            name = st.text_input("Аты-жөні")
            email = st.text_input("Электрондық пошта")
            password = st.text_input("Құпиясөз", type="password")
            role = st.selectbox("Рөл", list(ROLE), format_func=ROLE.get)
            group = st.selectbox("Оқу тобы", group_choices, format_func=format_group)
            if st.form_submit_button("Пайдаланушыны қосу", type="primary"):
                feedback(api("POST", "/users", json=dict(name=name, email=email, password=password,
                             role=role, group_id=group)), "Тіркелгі құрылды.")
    if not rows:
        return
    term = st.text_input("Пайдаланушы іздеу").casefold()
    keys = [key for key, row in rows.items() if term in (row["name"] + row["email"]).casefold()]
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
    pages = ["Шолу", "Тапсырмалар", "Жіберілген жұмыстар"]
    if role == "admin":
        pages += ["Пайдаланушылар", "Анықтамалықтар", "Қауіпсіздік журналы", "Testing Control Center"]
    with st.sidebar:
        st.html('<span class="ss-brand"><span class="ss-mark">S</span> StudySubmit</span>')
        st.text(user["name"])
        st.caption(ROLE[role])
        page = st.radio("Жұмыс кеңістігі", pages, label_visibility="collapsed")
        summary = api("GET", "/dashboard", silent=True)
        with st.expander("Хабарландырулар"):
            if summary:
                st.write(f'Алдағы аптада {summary["due_soon"]} тапсырманың мерзімі аяқталады.')
                if role == "teacher":
                    st.write(f'Тексеруді күткен жұмыс саны {summary["pending"]}.')
        if st.button("Шығу"):
            if api("DELETE", "/auth/session"):
                st.session_state.clear()
                st.rerun()
    banner(f'Сәлем, {user["name"].split()[0]}!' if page == "Шолу" else page, ROLE[role])
    if notice := st.session_state.pop("notice", None):
        st.toast(notice)
    if page == "Шолу":
        dashboard(role)
    elif page == "Тапсырмалар":
        assignments(role)
    elif page == "Жіберілген жұмыстар":
        submissions(role)
    elif page == "Пайдаланушылар":
        manage_users()
    elif page == "Анықтамалықтар":
        for tab, kind in zip(st.tabs(["Топтар", "Пәндер"]), ["groups", "subjects"]):
            with tab:
                catalog(kind)
    elif page == "Қауіпсіздік журналы":
        rows = api("GET", "/audit") or []
        st.dataframe([{"Әрекет": AUDIT.get(row["event"], row["event"]), "Пайдаланушы №": row["actor_id"],
                       "Уақыт": row["timestamp"]} for row in rows], hide_index=True)
    else:
        center()


main()
