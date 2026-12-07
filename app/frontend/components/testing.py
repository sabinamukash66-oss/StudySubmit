import json
import os
from html import escape
from urllib.parse import urlparse
from base64 import b64encode
from defusedxml import ElementTree as ET
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "reports"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
SECTIONS = {
    "01 — Архитектура": ("Компоненттерді және ықтимал ақауларды қараңыз.", "FastAPI, Streamlit, SQLModel", "python -m scripts.diagrams"),
    "02 — REST API": ("JSON сұрауларын, жауаптарды және HTTP күйін салыстырыңыз.", "Requests, Uvicorn", "python -m scripts.integration"),
    "03 — Дерекқор": ("CONNECT, CRUD, COMMIT және ROLLBACK кезеңдерін тексеріңіз.", "SQLModel, SQLite", "python -m scripts.integration"),
    "04 — Жүктеме": ("Виртуалды студенттердің бастапқы өлшемдері мен қайта тексеру.", "Locust, psutil, Plotly", "python -m scripts.load"),
    "05 — Қауіпсіздік": ("Рөлдер, валидация, сессиялар және жүктемелерді тексеру.", "Bandit, pytest", "bandit -r app -f json"),
    "06 — Автоматты тесттер": ("Тест күйі, орындалу уақыты және код қамтуы.", "pytest, TestClient, pytest-cov", "python -m pytest -v --cov=app"),
    "07 — CI/CD": ("Әр push және pull request үшін сапа кезеңдері.", "GitHub Actions, Docker Compose", ".github/workflows/test.yml"),
    "08 — Есептер": ("Зертханалық есептерді, графиктерді және қорғау материалдарын жүктеңіз.", "DOCX, PNG, SVG", None),
}

ARCHITECTURE = [
    ("Интерфейс", "Streamlit → REST API. Жарамсыз форма немесе үзіліп қалған сессия."),
    ("REST API", "HTTP → FastAPI. Қате HTTP күйі немесе жауап сызбасының өзгеруі."),
    ("Сервер", "FastAPI → SQLModel. Иелік ережесінің бұзылуы немесе мерзімді қате есептеу."),
    ("Дерекқор", "SQLModel → SQLite. Сыртқы кілттің бұзылуы немесе толық қайтарылмаған транзакция."),
    ("Кіру және рөлдер", "Argon2id → bearer → рөл. Мерзімі өткен сессияның қабылдануы немесе артық құқық."),
    ("Қауіпсіздік", "Валидация → аудит. Жарамсыз файлдың қабылдануы немесе құпия мәліметтің журналға түсуі."),
]


def safe_link(value):
    try:
        url = urlparse(value)
        return url.scheme in {"https", "http"} and bool(url.hostname) and not url.username and not url.password
    except ValueError:
        return False


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None


def attachment(path, title="Есепті жүктеу"):
    if path.is_file():
        st.download_button(title, path.read_bytes(), file_name=path.name, key=f"{title}-{path}", on_click="ignore")
    else:
        st.info("Тест орындалмаған")


def pipeline(names):
    st.html('<div class="ss-pipe">' + '<i>→</i>'.join(f"<span>{name}</span>" for name in names) + "</div>")


def results(source):
    path = source / "junit.xml"
    if not path.is_file():
        st.info("Тест орындалмаған")
        return
    root = ET.parse(path)
    rows = [{"Тест": test.attrib["name"], "Модуль": test.attrib["classname"],
             "Уақыт (с)": float(test.attrib["time"]),
             "Күй": "FAIL" if test.find("failure") is not None or test.find("error") is not None else
                    "SKIP" if test.find("skipped") is not None else "PASS"}
            for test in root.iter("testcase")]
    passed = sum(row["Күй"] == "PASS" for row in rows)
    first, second, third, fourth = st.columns(4)
    first.metric("PASS", passed)
    second.metric("FAIL", sum(row["Күй"] == "FAIL" for row in rows))
    suite = next(root.iter("testsuite"), root.getroot())
    fourth.metric("Орындалу уақыты", f'{float(suite.attrib.get("time", 0)):.2f} с')
    coverage = source / "coverage.xml"
    if coverage.is_file():
        rate = ET.parse(coverage).getroot().attrib["line-rate"]
        third.metric("Backend кодын қамту", f"{float(rate):.1%}")
    if rows:
        st.plotly_chart(px.histogram(rows, x="Күй", color="Күй"), width="stretch")
        result_table(rows)
    attachment(source / "pytest.txt")
    attachment(source / "tests.html", "HTML тест есебі")
    st.caption("Қорытынды. Кестеде таңдалған тест іске қосылымы көрсетілген.")


def load_results():
    base = REPORTS / "lab8/load"
    rows = read_json(base / "summary.json")
    if not rows:
        st.info("Тест орындалмаған")
        return
    st.dataframe(rows, hide_index=True, width="stretch")
    label = st.selectbox("Өлшем", ["Average (ms)", "Median (ms)", "P95 (ms)", "Throughput (success/s)", "RPS", "Error (%)", "CPU avg (%)", "RAM max (MiB)"])
    st.plotly_chart(px.line(rows, x="Users", y=label, markers=True), width="stretch")
    selected = st.selectbox("Виртуалды студенттер", [row["Users"] for row in rows])
    row = next(item for item in rows if item["Users"] == selected)
    for (label, cap), column in zip([("CPU avg (%)", 100), ("RAM max (MiB)", 512)], st.columns(2)):
        value = row[label]
        with column:
            st.plotly_chart(go.Figure(go.Indicator(mode="gauge+number", value=value, title={"text": label},
                            gauge={"axis": {"range": [0, max(value * 1.1, cap)]}, "bar": {"color": "#7950f2"}})),
                            width="stretch")
    attachment(base / f"{selected}.html", "Locust HTML есебі")
    attachment(base / f"{selected}_stats.csv", "Сұраулар CSV")
    attachment(base / f"{selected}.resources.csv", "CPU және RAM CSV")
    repeated = read_json(base / "retest/summary.json")
    if repeated:
        st.subheader("100 пайдаланушы · QueuePool түзетуі")
        before = next(item for item in rows if item["Users"] == 100)
        after = repeated[0]
        st.html(f"""<div class="qa-compare">
          <div class="qa-tile"><span>Бастапқы өлшем</span><b>{before['Failures']} қате</b>{before['Requests']:,} сұрау</div>
          <div class="qa-tile"><span>Түзетуден кейін</span><b>{after['Failures']} қате</b>{after['Requests']:,} сұрау · P95 {after['P95 (ms)']/1000:g} с</div>
        </div>""")
        fifty = next(item for item in rows if item["Users"] == 50)
        st.dataframe([{"Сценарий": name, "P95 (мс)": item["P95 (ms)"], "Сәтті сұрау/с": item["Throughput (success/s)"],
                        "Қате (%)": item["Error (%)"]} for name, item in
                       [("50 студент", fifty), ("100 студент · бастапқы", before), ("100 студент · қайта", after)]],
                      hide_index=True, width="stretch")
        attachment(base / "retest/100.html", "Қайта тексеріс HTML")
    st.caption("5–100 пайдаланушының ұзақ сценарийлері алдыңғы нұсқада орындалды. CPU және RAM тек жүктемеге арналған Uvicorn үдерісінен өлшенген.")
    smoke = read_json(REPORTS / "final/load-smoke.json")
    if smoke:
        st.markdown("**Соңғы нұсқаның қысқа тексерісі**")
        st.dataframe(smoke, hide_index=True, width="stretch")


def result_table(rows):
    import pandas as pd
    frame = pd.DataFrame(rows)
    column = "Күй" if "Күй" in frame.columns else "result"
    styles = dict(zip(("PASS", "FAIL"), ("background-color:#dff5ba;color:#245018", "background-color:#ffe1e7;color:#8c2342")))
    st.dataframe(frame.style.map(lambda value: styles.get(value, ""), subset=[column]), hide_index=True, width="stretch")


def api_results(source):
    path = source / "api.json"
    rows = read_json(path)
    if rows:
        result_table([{key: row[key] for key in ("method", "endpoint", "expected", "actual", "result")} for row in rows])
        index = st.selectbox("HTTP сұрауы", range(len(rows)), format_func=lambda idx: f'{rows[idx]["method"]} {rows[idx]["endpoint"]} / {rows[idx]["actual"]}')
        st.json(rows[index])
        st.caption("Қорытынды. Қате JSON үшін 400, дерек сызбаға сәйкес келмесе 422 қайтарылады.")
    swagger = os.getenv("STUDYSUBMIT_SWAGGER_URL", "http://localhost:8000/docs")
    if safe_link(swagger):
        st.link_button("Swagger ашу", swagger)
    attachment(path)


def database_results(source):
    path = source / "database.json"
    rows = read_json(path)
    if rows:
        st.dataframe([{"Операция": row["operation"], "Күй": row["result"]} for row in rows], hide_index=True)
        index = st.selectbox("Транзакция кезеңі", range(len(rows)), format_func=lambda idx: rows[idx]["operation"])
        left, right = st.columns(2)
        left.json({"Операцияға дейін": rows[index]["before"]})
        right.json({"Операциядан кейін": rows[index]["after"]})
        st.caption("Қорытынды. NOT NULL қатесінен кейін дерекқор бастапқы күйіне оралды.")
    attachment(path)


def security_results(source):
    shield = ASSETS / "shield.svg"
    encoded = b64encode(shield.read_bytes()).decode("ascii")
    st.html(f'<img width="110" height="100" alt="Қауіпсіздік қалқаны" src="data:image/svg+xml;base64,{encoded}">')
    path = source / "bandit.json"
    data = read_json(path)
    if data is not None:
        st.metric("Bandit ескертулері", len(data["results"]))
        if data["results"]:
            st.dataframe(data["results"], hide_index=True)
        else:
            st.success("PASS · Bandit ескерту таппады")
    rows = read_json(source / "security.json")
    if rows:
        result_table([{key: value for key, value in row.items() if key != "response"} for row in rows])
        attachment(source / "security.json", "Қауіпсіздік сценарийлері")
    attachment(path, "Bandit JSON есебі")
    attachment(REPORTS / "lab7/audit.md", "Бастапқы AI аудиті")
    attachment(REPORTS / "final/audit.md", "Соңғы код аудиті")


def architecture():
    pipeline(["Интерфейс", "REST API", "FastAPI", "SQLModel", "SQLite"])
    steps = "".join(f"<details><summary>{title}</summary><p>{detail}</p></details>" for title, detail in ARCHITECTURE)
    st.html(f'<div class="qa-steps">{steps}</div>')
    path = REPORTS / "graphs/architecture.png"
    if path.is_file():
        st.image(str(path))
    attachment(REPORTS / "lab8/architecture.md")


def documents():
    for path, title in (
        (ROOT / "docs/Lab_07_Report.docx", "№7 зертханалық есеп"),
        (ROOT / "docs/Lab_08_Report.docx", "№8 зертханалық есеп"),
        (ROOT / "docs/Instructor_KZ.md", "Оқытушы нұсқаулығы"),
        (ROOT / "docs/Defense_KZ.md", "Қорғауға дайындық"),
        (REPORTS / "graphs/architecture.svg", "Архитектура диаграммасы"),
        (REPORTS / "graphs/er.svg", "ER диаграммасы"),
        (REPORTS / "lab8/load/summary.csv", "Жүктеме кестесі"),
    ):
        attachment(path, title)
    with st.expander("Жүктеме графиктері"):
        for name, title in (("response-time", "Жауап уақыты"), ("throughput", "Өткізу қабілеті"),
                            ("error-rate", "Қате үлесі"), ("cpu", "CPU"), ("ram", "RAM")):
            attachment(REPORTS / f"graphs/{name}.png", title)


def ci_results():
    pipeline(["Checkout", "Python", "pytest", "Coverage", "Bandit", "Docker", "Artifacts"])
    github = os.getenv("STUDYSUBMIT_GITHUB_URL", "").rstrip("/")
    evidence = read_json(REPORTS / "final/github-actions.json")
    if evidence:
        status = evidence.get("conclusion") or evidence.get("state")
        labels = {"success": "Сәтті аяқталды", "failure": "Қате аяқталды", "queued": "Кезекте",
                  "in_progress": "Орындалып жатыр", "cancelled": "Тоқтатылды"}
        st.metric("GitHub Actions", labels.get(status, status or "Күйі белгісіз"))
        if evidence.get("commit"):
            st.caption(f"Тексерілген Git нұсқасы {evidence['commit'][:12]}")
        if safe_link(evidence.get("url", "")):
            st.link_button("Тексеріс нәтижесін ашу", evidence["url"])
    elif github and safe_link(github):
        st.link_button("GitHub Actions", github + "/actions")
        st.caption("Ағымдағы іске қосылым күйі GitHub Actions бетінде жарияланады.")
    else:
        st.info("GitHub Actions іске қосылымы расталмаған. Жұмыс ағыны репозиторийде дайын.")
    attachment(REPORTS / "lab8/ci.yml", "Workflow жүктеу")
    if (REPORTS / "final/docker.txt").is_file():
        attachment(REPORTS / "final/docker.txt", "Жергілікті Docker тексерісі")


def center():
    st.html(ASSETS / "quality.css")
    shield = b64encode((ASSETS / "shield.svg").read_bytes()).decode("ascii")
    title = escape("Тестілеуді басқару орталығы")
    st.html(f"""<section class="qa-hero"><div><p class="qa-eyebrow">STUDYSUBMIT · LAB 07 / 08</p>
      <h2>{title}</h2><p>Айғақтар, тексеру сценарийлері және қорғау материалдары.</p></div>
      <img alt="" aria-hidden="true" src="data:image/svg+xml;base64,{shield}"></section>""")
    lab7, lab8, audit_tab = st.tabs(["LAB 07 — Негізгі сапа", "LAB 08 — Кешенді тексеріс", "AI Code Audit"])
    with audit_tab:
        st.subheader("Codex арқылы код аудиті")
        audit_path = ROOT / "docs/AI_Code_Audit_KZ.md"
        if audit_path.is_file():
            try:
                audit_text = audit_path.read_text(encoding="utf-8", errors="replace")
                st.markdown(audit_text)
            except OSError as exc:
                st.warning(f"Аудит есебін оқу мүмкін болмады: {exc}")
        attachment(audit_path, "Codex аудитін жүктеу")
        attachment(REPORTS / "final/pytest.txt", "Аудиттен кейінгі pytest")
        attachment(REPORTS / "final/security.json", "Аудиттің HTTP дәлелдері")
    with lab7:
        for path, name in (
            (REPORTS / "graphs/er.png", "ER диаграммасы"),
            (REPORTS / "lab7/audit.md", "AI қауіпсіздік аудиті"),
            (REPORTS / "lab7/git.txt", "Бастапқы Git тарихы"),
        ):
            attachment(path, name)
    with lab8:
        section = st.selectbox("Тексеру бағыты", list(SECTIONS))
        selected = st.radio("Дерек көзі", ["Соңғы тексеріс", "Алдыңғы есеп"], horizontal=True,
                            help="Мұрағатталған Locust сценарийлері бөлек белгіленеді.")
        source = REPORTS / ("final" if selected == "Соңғы тексеріс" else "lab8")
        description, tools, command = SECTIONS[section]
        st.subheader(section)
        st.write(description)
        st.caption(tools)
        if command:
            with st.expander("Тексеру пәрмені"):
                st.code(command, language="bash")
        if section.startswith("01"):
            architecture()
        elif section.startswith("02"):
            api_results(source)
        elif section.startswith("03"):
            database_results(source)
        elif section.startswith("04"):
            load_results()
        elif section.startswith("05"):
            security_results(source)
        elif section.startswith("06"):
            results(source)
        elif section.startswith("07"):
            ci_results()
        else:
            documents()
