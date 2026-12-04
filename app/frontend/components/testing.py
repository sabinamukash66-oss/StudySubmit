import json
from base64 import b64encode
from defusedxml import ElementTree as ET
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

REPORTS = Path(__file__).resolve().parents[3] / "reports"
SECTIONS = {
    "01 — System Architecture": ("Компоненттердің байланысын және интеграция нүктелерін көрсету.", "FastAPI, Streamlit, SQLModel, Matplotlib", "python -m scripts.diagrams"),
    "02 — API Integration": ("Нақты HTTP сұраулар арқылы API келісімшартын тексеру.", "Requests, Uvicorn", "python -m scripts.integration"),
    "03 — Database Integrity": ("SQLite транзакциясы мен деректер тұтастығын тексеру.", "SQLModel, SQLAlchemy, SQLite", "python -m scripts.integration"),
    "04 — Load Testing": ("5, 20, 50 және 100 виртуалды студент жүктемесін салыстыру.", "Locust, psutil, Plotly", "python -m scripts.load"),
    "05 — Security Audit": ("Сервер кодын және қолжетімділік шектеулерін тексеру.", "Bandit, pytest, Codex", "bandit -r app -f json"),
    "06 — Automated Testing": ("Автоматты тесттер мен код қамтуын талдау.", "pytest, TestClient, pytest-cov", "python -m pytest -v --cov=app"),
    "07 — CI/CD Pipeline": ("Push және pull request кезінде тексеруді автоматтандыру.", "GitHub Actions", ".github/workflows/test.yml"),
}


def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else None


def attachment(path, title="Есепті жүктеу"):
    if path.is_file():
        st.download_button(title, path.read_bytes(), file_name=path.name, key=f"{title}-{path}", on_click="ignore")
    else:
        st.info("Тест орындалмаған")


def pipeline(names):
    st.html('<div class="ss-pipe">' + '<i>→</i>'.join(f"<span>{name}</span>" for name in names) + "</div>")


def results():
    path = REPORTS / "lab8/junit.xml"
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
    first, second, third = st.columns(3)
    first.metric("PASS", passed)
    second.metric("FAIL", sum(row["Күй"] == "FAIL" for row in rows))
    coverage = REPORTS / "lab8/coverage.xml"
    if coverage.is_file():
        rate = ET.parse(coverage).getroot().attrib["line-rate"]
        third.metric("Backend кодын қамту", f"{float(rate):.1%}")
    if rows:
        st.plotly_chart(px.histogram(rows, x="Күй", color="Күй"), use_container_width=True)
        st.dataframe(rows, hide_index=True, use_container_width=True)
    attachment(REPORTS / "lab8/pytest.txt")
    attachment(REPORTS / "lab8/tests.html", "HTML тест есебі")
    st.caption("Қорытынды. Кестеде соңғы жергілікті тест іске қосылымының нәтижелері көрсетілген.")


def load_results():
    base = REPORTS / "lab8/load"
    rows = read_json(base / "summary.json")
    if not rows:
        st.info("Тест орындалмаған")
        return
    st.dataframe(rows, hide_index=True, use_container_width=True)
    label = st.selectbox("Өлшем", ["P95 (ms)", "RPS", "Error (%)", "CPU avg (%)", "RAM max (MiB)"])
    st.plotly_chart(px.line(rows, x="Users", y=label, markers=True), use_container_width=True)
    selected = st.selectbox("Виртуалды студенттер", [row["Users"] for row in rows])
    row = next(item for item in rows if item["Users"] == selected)
    for (label, cap), column in zip([("CPU avg (%)", 100), ("RAM max (MiB)", 512)], st.columns(2)):
        value = row[label]
        with column:
            st.plotly_chart(go.Figure(go.Indicator(mode="gauge+number", value=value, title={"text": label},
                            gauge={"axis": {"range": [0, max(value * 1.1, cap)]}, "bar": {"color": "#7950f2"}})),
                            use_container_width=True)
    attachment(base / f"{selected}.html", "Locust HTML есебі")
    attachment(base / f"{selected}_stats.csv", "Сұраулар CSV")
    attachment(base / f"{selected}.resources.csv", "CPU және RAM CSV")
    repeated = read_json(base / "retest/summary.json")
    if repeated:
        st.subheader("100 пайдаланушы, түзетуден кейін")
        st.dataframe(repeated, hide_index=True, use_container_width=True)
        attachment(base / "retest/100.html", "Қайта тексеріс HTML")
    st.caption("Қорытынды. Үдеріс көрсеткіштері тек жүктемеге арналған Uvicorn серверінен өлшенді.")


def api_results():
    path = REPORTS / "lab8/api.json"
    rows = read_json(path)
    if rows:
        st.dataframe([{key: row[key] for key in ("method", "endpoint", "expected", "actual", "result")} for row in rows],
                     use_container_width=True, hide_index=True)
        index = st.selectbox("HTTP сұрауы", range(len(rows)), format_func=lambda idx: f'{rows[idx]["method"]} {rows[idx]["endpoint"]} / {rows[idx]["actual"]}')
        st.json(rows[index])
        st.caption("Қорытынды. Қате JSON үшін 400, дерек сызбаға сәйкес келмесе 422 қайтарылады.")
    attachment(path)


def database_results():
    path = REPORTS / "lab8/database.json"
    rows = read_json(path)
    if rows:
        st.dataframe([{"Операция": row["operation"], "Күй": row["result"]} for row in rows], hide_index=True)
        index = st.selectbox("Транзакция кезеңі", range(len(rows)), format_func=lambda idx: rows[idx]["operation"])
        left, right = st.columns(2)
        left.json({"Операцияға дейін": rows[index]["before"]})
        right.json({"Операциядан кейін": rows[index]["after"]})
        st.caption("Қорытынды. NOT NULL қатесінен кейін дерекқор бастапқы күйіне оралды.")
    attachment(path)


def security_results():
    shield = Path(__file__).resolve().parents[1] / "assets/shield.svg"
    encoded = b64encode(shield.read_bytes()).decode("ascii")
    st.html(f'<img width="110" height="100" alt="Қауіпсіздік қалқаны" src="data:image/svg+xml;base64,{encoded}">')
    path = REPORTS / "lab8/bandit.json"
    data = read_json(path)
    if data is not None:
        st.metric("Bandit ескертулері", len(data["results"]))
        if data["results"]:
            st.dataframe(data["results"], hide_index=True)
        else:
            st.success("PASS · Bandit ескерту таппады")
    attachment(path, "Bandit JSON есебі")
    attachment(REPORTS / "lab7/audit.md", "AI аудит есебі")


def center():
    lab7, lab8 = st.tabs(["LAB 07 — Foundation & Quality", "LAB 08 — Advanced Testing"])
    with lab7:
        section = st.selectbox("Бөлім", ["Архитектура", "ER-диаграмма", "API Tests", "AI Code Audit", "Docker", "Git Repository", "Documentation"])
        if section in {"Архитектура", "ER-диаграмма"}:
            path = REPORTS / "graphs" / ("architecture.png" if section == "Архитектура" else "er.png")
            if path.is_file():
                st.image(str(path))
            attachment(path)
        elif section == "API Tests":
            attachment(REPORTS / "lab7/pytest.txt")
        elif section == "AI Code Audit":
            attachment(REPORTS / "lab7/audit.md")
        elif section == "Docker":
            attachment(REPORTS / "lab7/docker.txt")
        elif section == "Git Repository":
            attachment(REPORTS / "lab7/git.txt")
        else:
            attachment(REPORTS / "lab7/documentation.md")
    with lab8:
        section = st.selectbox("Тексеру бағыты", list(SECTIONS))
        description, tools, command = SECTIONS[section]
        st.subheader(section)
        st.write(description)
        st.caption(tools)
        st.code(command, language="bash")
        if section.startswith("01"):
            pipeline(["Streamlit", "REST API", "FastAPI", "SQLModel", "SQLite"])
            path = REPORTS / "graphs/architecture.png"
            if path.is_file():
                st.image(str(path))
            attachment(REPORTS / "lab8/architecture.md")
        elif section.startswith("02"):
            api_results()
        elif section.startswith("03"):
            database_results()
        elif section.startswith("04"):
            load_results()
        elif section.startswith("05"):
            security_results()
        elif section.startswith("06"):
            results()
        else:
            pipeline(["Checkout", "Python", "Dependencies", "pytest", "Coverage", "Bandit", "Artifacts"])
            st.info("Тест орындалмаған · GitHub Actions")
            attachment(REPORTS / "lab8/ci.yml", "Workflow жүктеу")
