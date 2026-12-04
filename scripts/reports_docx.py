"""Build the two university reports from generated evidence."""
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

ROOT = Path("reports")
QUESTIONS = [
    ("Интеграциялық тест нені тексереді?", "Бірнеше компонент деректі келісім бойынша алмастыратынын тексереді."),
    ("Unit және Integration тесттің айырмасы қандай?", "Unit бір компонентті, Integration компоненттердің бірлескен жұмысын тексереді."),
    ("REST API деген не?", "HTTP әдістері арқылы ресурстармен жұмыс істеуге арналған интерфейс."),
    ("200, 201 және 204 нені білдіреді?", "200 — сәтті жауап, 201 — ресурс жасалды, 204 — сәтті жауаптың денесі бос."),
    ("400, 401, 403, 404 және 422 қашан беріледі?", "Қате синтаксис, аутентификация жоқ, рұқсат жоқ, ресурс табылмады және валидация қатесі."),
    ("Транзакция не үшін қажет?", "Өзгерістер толық бекітіледі немесе қайтарылады."),
    ("Rollback қалай тексерілді?", "Уақытша INSERT орындалды, NOT NULL қатесі туындады, бастапқы тізім кейінгі тізіммен салыстырылды."),
    ("Locust не өлшейді?", "Сұрау саны, қате саны, өткізу қабілеті және жауап уақытының үлестірімі."),
    ("Медиана мен P95 нені білдіреді?", "Медиана — 50-процентиль. P95 — сұраулардың шамамен 95 пайызы орындайтын уақыт."),
    ("CPU мен RAM қалай өлшенді?", "psutil жеке Uvicorn үдерісін бақылап, CPU пайызын және RSS MiB мәнін жазды."),
    ("Bandit және pytest-cov не үшін қолданылады?", "Bandit Python кодын статикалық талдайды. pytest-cov тесттер орындаған код жолдарын санайды."),
    ("CI/CD не береді?", "Push немесе pull request кезінде сапа тексерістерін қайталайды және есептерді сақтайды."),
]


def read(path):
    file = ROOT / path
    return json.loads(file.read_text()) if file.is_file() else None


def new_document(number, theme):
    document = Document()
    section = document.sections[0]
    section.header.paragraphs[0].text = f"StudySubmit   |   №{number} зертханалық жұмыс"
    for style in document.styles:
        if style.type in (1, 2):
            style.font.name = "Times New Roman"
            style.font.color.rgb = RGBColor(0, 0, 0)
    normal = document.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1
    document.styles["Heading 1"].font.size = Pt(15)
    document.styles["Heading 2"].font.size = Pt(13)
    document.styles["Title"].font.size = Pt(19)
    for border in document.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    para = document.add_paragraph("Университет __________________________________\nКафедра ______________________________________")
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title = document.add_paragraph(f"№{number} зертханалық жұмыс", style="Title")
    title.paragraph_format.space_before = Pt(110)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text in (theme, "StudySubmit", "№5 нұсқа. Университеттік LMS"):
        document.add_paragraph(text).alignment = WD_ALIGN_PARAGRAPH.CENTER
    para = document.add_paragraph("Орындаған __________________________________\nТобы _______________________________________\nТексерген ___________________________________")
    para.paragraph_format.space_before = Pt(70)
    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    year = document.add_paragraph("2026 жыл")
    year.paragraph_format.space_before = Pt(105)
    year.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_page_break()
    return document


def paragraphs(document, *values):
    for value in values:
        document.add_paragraph(value)


def code(document, value):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.keep_together = True
    run = paragraph.add_run(value)
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string("353E73")


def table(document, headers, rows):
    grid = document.add_table(rows=1, cols=len(headers))
    grid.style = "Table Grid"
    marker = OxmlElement("w:tblHeader")
    grid.rows[0]._tr.get_or_add_trPr().append(marker)
    for cell, label in zip(grid.rows[0].cells, headers):
        cell.text = str(label)
        cell.paragraphs[0].runs[0].bold = True
        shade = OxmlElement("w:shd")
        shade.set(qn("w:fill"), "E9E4FF")
        cell._tc.get_or_add_tcPr().append(shade)
    for row in rows:
        for cell, value in zip(grid.add_row().cells, row):
            cell.text = str(value)
    for row in grid.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_before = Pt(3)
                paragraph.paragraph_format.space_after = Pt(3)
                for run in paragraph.runs:
                    run.font.size = Pt(10)


def picture(document, path, caption, width=5.85):
    filename = ROOT / path
    if filename.is_file():
        document.add_picture(str(filename), width=Inches(width))
        document.paragraphs[-1].paragraph_format.keep_with_next = True
        document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph = document.add_paragraph(caption, style="Caption")
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def testing_numbers():
    junit = ROOT / "lab8/junit.xml"
    coverage = ROOT / "lab8/coverage.xml"
    if not (junit.is_file() and coverage.is_file()):
        return None
    counts = etree.parse(junit, etree.XMLParser(resolve_entities=False, no_network=True)).getroot().find("testsuite").attrib
    percent = float(etree.parse(coverage, etree.XMLParser(resolve_entities=False, no_network=True)).getroot().attrib["line-rate"])
    return int(counts["tests"]), int(counts["failures"]) + int(counts["errors"]), percent


def research(document):
    document.add_heading("Пәндік аймақ және технологиялар", 1)
    paragraphs(document, "StudySubmit студентке тапсырма көруге және жұмыс жіберуге мүмкіндік береді. Оқытушы пән мен топқа тапсырма жариялап, баға және пікір береді. Әкімші пайдаланушыларды, топтар мен пәндерді реттейді.",
               "Бастапқы MVC жобасы ASP.NET Identity және SQL Server қолданды. Python нұсқасында Streamlit браузер интерфейсін береді. Requests HTTP сұрауларын FastAPI-ға жеткізеді. SQLModel пен SQLAlchemy SQLite транзакцияларын басқарады. Codex кодты тасымалдау мен ревьюге, есептер мен автоматты тексерістерді дайындауға қолданылды.")


def lab7():
    document = new_document(7, "Автоматтандырылған компоненттік тестілеу және жобаны кешенді қорғау")
    document.add_heading("Жұмыстың мақсаты", 1)
    paragraphs(document, "Оқу жүйесінің негізгі компоненттерін іске қосу, FastAPI маршруттарын автоматты тестілеу, backend қауіпсіздігін қарап шығу және екі компонентті Docker арқылы орналастыру.")
    research(document)
    document.add_heading("Деректер моделі", 1)
    paragraphs(document, "Тапсырма пәнге, топқа және оқытушыға тиесілі. Жұмыс тапсырма мен студентке тиесілі. Бір жұмысқа бір баға жазылады. Деректер SqlModel моделінен алынған сыртқы кілттер арқылы байланысады.")
    picture(document, "graphs/er.png", "1-сурет. SQLite дерекқорының ER диаграммасы")
    document.add_heading("Маршруттарды тестілеу", 1)
    paragraphs(document, "FastAPI TestClient ASGI қосымшасына тесттік сұрау жібереді. Fixture әр тестке жеке SQLite көшірмесін береді. /items маршруты нақты Assignment кестесін пайдаланады.")
    code(document, 'response = client.get("/items", headers=headers["student"])\nassert response.status_code == 200\nassert len(response.json()) == 6')
    paragraphs(document, "Сынақ HTTP күй кодын, жауаптың JSON топтамасын және оқу дерекқорындағы объект санын тексереді.")
    table(document, ["Тексеру", "Күтілетін күй", "Мағынасы"], [
        ("GET /items", 200, "Топтағы тапсырмалар тізімі"), ("POST /items", 201, "Оқытушы тапсырма жасайды"),
        ("POST /items, бос JSON", 422, "Міндетті өрістер жоқ"),
    ])
    code(document, "python -m pytest -v tests/test_api.py")
    test_output = ROOT / "lab7/pytest.txt"
    if test_output.is_file():
        lines = [line.strip(" =") for line in test_output.read_text().splitlines() if " passed" in line and line.startswith("=")]
        if lines:
            paragraphs(document, "Нақты pytest нәтижесі — " + lines[-1] + ".")
    document.add_heading("AI аудит және түзетулер", 1)
    paragraphs(document, "Валидация қателері кіріс деректі қайтармайтын етіп өңделді. Рөлдер, файл иелігі, файл көлемі, сигнатурасы, SQL параметрлеуі және XSS тәуекелі тексерілді. WAL режимінде fixture көшіруге SQLite Backup API қолданылды. Тапсырманы жаңартқан соң толық жауап алу үшін ORM объектісі commit-тен кейін жаңартылады. Толық тізім reports/lab7/audit.md файлында.")
    document.add_heading("Docker және Git", 1)
    code(document, "docker compose down\ndocker compose up --build -d --wait\ndocker compose ps\ngit log --oneline")
    docker = ROOT / "lab7/docker-verification.json"
    status = json.loads(docker.read_text()) if docker.is_file() else None
    paragraphs(document, "Docker екі қызметті ішкі желіге қосады. SQLite тұрақты томда сақталады. " +
               (f"Нақты тексеріс нәтижесі — {status['summary']}." if status else "Контейнерлік тексеріс журналы reports/lab7/docker.txt файлында."),
               "Даму кезеңдері жергілікті Git тарихында сақталды. README ішінде орналастыру және тест командалары берілген.")
    picture(document, "screenshots/01-landing-desktop.png", "2-сурет. StudySubmit басты бетінің браузерлік түсірілімі")
    document.add_heading("Қорытынды", 1)
    paragraphs(document, "FastAPI, SQLite және Streamlit оқу жүйесі ретінде біріктірілді. Тесттер негізгі API келісімшартын және деректерге қол жеткізу шекарасын тексеруге мүмкіндік берді.")
    document.save("docs/Lab_07_Report.docx")


def lab8():
    document = new_document(8, "Ақпараттық жүйені интеграциялық, жүктемелік және қауіпсіздік бойынша кешенді тестілеу")
    document.add_heading("Жұмыстың мақсаты", 1)
    paragraphs(document, "Архитектура байланыстарын талдау, нақты HTTP және SQLite операцияларын тексеру, жүктеме өлшемдерін салыстыру, қауіпсіздік пен сапа тексерістерін автоматтандыру.")
    research(document)
    document.add_heading("1. Жүйе архитектурасы", 1)
    picture(document, "graphs/architecture.png", "1-сурет. Жұмыс ағыны, қауіпсіздік және сапа бақылауы")
    table(document, ["Компонент", "Екі ықтимал ақау", "Байланыс"], [
        ("Браузер", "Мобильді орналасу, ажыраған WebSocket", "Браузер–Streamlit"),
        ("Streamlit", "Сеанс күйі, қате backend URL", "Streamlit–API"),
        ("REST API", "Күй коды, жарамсыз JSON", "Requests–HTTP"),
        ("FastAPI", "Рөл, ресурс иелігі", "API–авторизация"),
        ("SQLModel", "Модель сәйкессіздігі, толық емес транзакция", "ORM–SQLite"),
        ("SQLite", "FK бұзылуы, жазу блокталуы", "ORM–SQLite"),
    ])
    document.add_heading("2. REST API интеграциясы", 1)
    code(document, "python -m scripts.integration\nresponse = sender.request(method, host + endpoint, timeout=10, **extra)")
    paragraphs(document, "Requests нақты loopback HTTP серверіне сұрау жібереді. Жауаптың күйі, денесі және күтілетін мәні api.json файлында сақталады. Қате JSON үшін 400. Оқылатын, бірақ схемаға сәйкес келмейтін JSON үшін 422. PUT тексерісі өзгертілген атауды да салыстырады.")
    api = read("lab8/api.json")
    if api:
        table(document, ["Әдіс", "Маршрут", "Күтілген", "Нақты", "Нәтиже"],
              [(row["method"], row["endpoint"], row["expected"], row["actual"], row["result"]) for row in api])
    document.add_heading("3. Дерекқор тұтастығы", 1)
    code(document, "session.add(Group())\nsession.flush()  # NOT NULL қатесі\nsession.rollback()")
    paragraphs(document, "Бөлек SQLite қорында CONNECT, INSERT, SELECT, UPDATE, DELETE, COMMIT және ROLLBACK орындалды. Алдымен уақытша топ жазылды, содан кейін атаусыз топ қате шығарды. Rollback нәтижесі бастапқы дерекпен салыстырылды.")
    rows = read("lab8/database.json")
    if rows:
        rollback = rows[-1]
        table(document, ["Алдында", "Транзакция ішінде", "Кейін", "Нәтиже"], [
            (", ".join(rollback["before"]["original"]), ", ".join(rollback["before"]["pending"]),
             ", ".join(rollback["after"]), rollback["result"])])
    document.add_heading("4. Жүктемелік тестілеу", 1)
    code(document, "python -m scripts.load\npython -m scripts.load_summary")
    paragraphs(document, "Locust виртуалды студенттерінің тапсырма, кабинет және жіберілген жұмыстар сұраулары өлшенді. psutil тек жергілікті Uvicorn үдерісінің CPU пайызын және RSS жадын жинады. Throughput — бір секундтағы сәтті жауаптар, RPS — бір секундтағы барлық жауаптар. Өлшемдер жергілікті компьютерде жиналды, сол ортада Docker құрастыру мен басқа тексерістер де жүргізілді.")
    loads = read("lab8/load/summary.json") or []
    if loads:
        table(document, ["Адам", "Секунд", "Орташа / P50 / P95, мс", "RPS / сәтті RPS", "Сұрау / қате", "Қате, %"],
              [(row["Users"], row["Duration (s)"], f'{row["Average (ms)"]} / {row["Median (ms)"]} / {row["P95 (ms)"]}',
                f'{row["RPS"]} / {row["Throughput (success/s)"]}', f'{row["Requests"]} / {row["Failures"]}', row["Error (%)"]) for row in loads])
        table(document, ["Адам", "CPU орташа, %", "RAM шыңы, MiB"],
              [(row["Users"], row["CPU avg (%)"], row["RAM max (MiB)"]) for row in loads])
        if len(loads) == 4:
            a, b = loads[-2:]
            paragraphs(document, f'50 және 100 студентте P95 тиісінше {a["P95 (ms)"]} және {b["P95 (ms)"]} мс, өткізу қабілеті {a["Throughput (success/s)"]} және {b["Throughput (success/s)"]} сәтті сұрау/с. CPU орташа мәні {a["CPU avg (%)"]}% → {b["CPU avg (%)"]}%. Келесі өлшемде кіру мен тұрақты оқу ағынын бөлек салыстыру, қайталанатын сұрауларды азайту және SQLite жазу кідірісін бақылау ұсынылады.')
        for index, name in enumerate(("response-time", "throughput", "error-rate", "cpu", "ram"), 2):
            picture(document, f"graphs/{name}.png", f"{index}-сурет. Locust сценарийлерінің өлшемі", width=4.7)
    else:
        paragraphs(document, "Тест орындалмаған.")
    repeated = read("lab8/load/retest/summary.json") or []
    if repeated and len(loads) == 4:
        before, after = loads[-1], repeated[0]
        paragraphs(document, f'100 пайдаланушыда бастапқы тексерісте SQLAlchemy байланыс пулының күту шегі тіркелді. Argon2 тексерісі кезінде байланыс босатылып, пул параметрлері жаңартылды. 180 секундтық қайта тексерісте қате үлесі {before["Error (%)"]}% → {after["Error (%)"]}%, P95 {before["P95 (ms)"]} → {after["P95 (ms)"]} мс болды. Екі нәтиже reports/lab8/load және reports/lab8/load/retest бумаларында сақталған.')
    document.add_heading("5. Қауіпсіздік аудиті", 1)
    code(document, "bandit -r app -f json -o reports/lab8/bandit.json")
    bandit = read("lab8/bandit.json")
    paragraphs(document, f"Bandit ескертулерінің саны — {len(bandit['results'])}." if bandit else "Тест орындалмаған.",
               "Жарамсыз және әлсіз пароль, қате кіру, авторизациясыз сұрау, рөл шекарасы, файл иелігі, көлем мен сигнатура, құпия мәндерді жасырған жауаптар, SQL параметрлеуі және интерфейстегі мәтіннің қауіпсіз рендері қаралды. Codex ревьюі reports/lab7/audit.md файлында.")
    document.add_heading("6. Автоматты тесттер", 1)
    code(document, "python -m pytest -v --cov=app --junitxml=reports/lab8/junit.xml")
    numbers = testing_numbers()
    if numbers:
        count, bad, covered = numbers
        table(document, ["Саны", "Өткен", "Қате", "Backend қамту"], [(count, count - bad, bad, f"{covered:.1%}")])
    paragraphs(document, "API, бизнес ережелері, SQLite, қауіпсіздік, бірлік және шекаралық тексерулер бар. Түпнұсқа pytest.txt, tests.html, coverage/index.html, coverage.xml және junit.xml файлдарында.")
    document.add_heading("7. CI/CD", 1)
    paragraphs(document, "Checkout → Setup Python → Install Dependencies → pytest → Coverage → Bandit → Upload Artifacts. Жұмыс ағыны push және pull request оқиғаларына тіркелген. GitHub Actions іске қосылуы әлі расталмаған.")
    picture(document, "screenshots/09-testing-center.png", "7-сурет. Testing Control Center браузерде")
    document.add_heading("Бақылау сұрақтары", 1)
    paragraphs(document, "Оқытушының нақты сұрақтар тізімі берілмегендіктен, зертханалық тапсырма тақырыптарына сай 12 сұрақ қолданылды.")
    for index, (question, answer) in enumerate(QUESTIONS, 1):
        p = document.add_paragraph()
        p.add_run(f"{index}. {question} ").bold = True
        p.add_run(answer)
    document.add_heading("Қорытынды", 1)
    paragraphs(document, "HTTP, SQLite, қауіпсіздік және жүктеме нәтижелері бөлек артефактілермен сақталды. Testing Control Center оқу демонстрациясында осы файлдарды пайдаланады.")
    document.save("docs/Lab_08_Report.docx")


if __name__ == "__main__":
    lab7()
    lab8()
