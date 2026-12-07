"""Build the two university reports from generated evidence."""
import ast
import json
import subprocess
import re
from textwrap import wrap
from pathlib import Path

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT / "reports"
QUESTIONS = [
    ("Интеграциялық тестілеудің негізгі мақсаты қандай?",
     "Компоненттер арасындағы келісімді нақты дерек пен әрекет арқылы тексеру. StudySubmit жүйесінде HTTP сынағы оқытушының тапсырма жасауы, өзгертуі және жоюы FastAPI, SQLModel және SQLite арқылы бір тізбек болып жұмыс істейтінін көрсетеді. CRUD тізбегі сәтті болса да, топтағы студенттің сол тапсырманы көретінін және бөтен қолданушының оған қол жеткізе алмайтынын бөлек тексеру қажет."),
    ("Unit Testing және Integration Testing айырмашылығы неде?",
     "Бірлік сынағы шағын ережені оқшау тексереді. Мысалы, бағалау критерийінің ұпайы жоғарғы шегінен аспауға тиіс. Интеграциялық сынақ компоненттер арасындағы әрекетті бақылайды. Оқытушының файлды тексеріп, сақталған ұпайдың студент журналында көрінуі API, дерекқор және рөл тексерісінің өзара үйлесімін көрсетеді."),
    ("REST API тестілеу кезінде HTTP статус-кодтары нені білдіреді?",
     "200 сұраудың сәтті орындалғанын, 201 ресурс жасалғанын, 204 жауап денесі жоқ екенін білдіреді. StudySubmit жарамсыз JSON үшін 400, аутентификациясыз сұрау үшін 401, жеткіліксіз рұқсат үшін 403, жоқ жазба үшін 404 және жарамды JSON ішіндегі схема қатесі үшін 422 қайтарады. Күй кодымен бірге жауап денесін және дерекқорға тигізген әсерді салыстыру маңызды."),
    ("Жүктемелік тестілеудің қандай түрлері бар?",
     "Қалыпты жүктеме сынағы күтілетін пайдаланушы санын тексереді. Стресс-сынақ шектеуге дейін жүктемені өсіреді. Секірмелі сынақ пайдаланушылардың күрт көбеюін, ұзақ сынақ бірнеше сағаттағы тұрақтылық пен ресурстың жиналуын, ал көлемдік сынақ үлкен дерек көлемінің әсерін өлшейді. StudySubmit үшін 5, 20, 50 және 100 виртуалды пайдаланушы қысқа сатылы сценарийлерде салыстырылды."),
    ("Response Time және Throughput көрсеткіштері нені сипаттайды?",
     "Жауап уақыты клиенттің сұрау жібергенінен жауап алғанына дейінгі мерзімді өлшейді. P95 сұраулардың 95 пайызы осы уақыт ішінде аяқталғанын білдіреді. Өткізу қабілеті бір уақыт бірлігінде аяқталған жұмысты білдіреді. Бастапқы 100 пайдаланушы сынағында сәтті жауаптар секундына 3,24-ке азайып, ал жаңа өлшеуде P95 3,2 секундқа түсті. Бұл көрсеткіштерді қате үлесімен бірге қарау қажет."),
    ("SQL транзакцияларының тұтастығы қалай қамтамасыз етіледі?",
     "Транзакция өз өзгерістерін біртұтас операция ретінде бекітеді немесе кері қайтарады. NOT NULL және сыртқы кілт сияқты шектеулер жарамсыз күйдің сақталуына жол бермейді. StudySubmit сынағы уақытша «Pending» тобын жазып, әдейі NOT NULL қатесін тудырды. ROLLBACK орындалған соң топтар тізімі бастапқы тізіммен салыстырылды."),
    ("Қауіпсіздік тестілеуінің негізгі міндеттері қандай?",
     "Жүйенің деректерді қорғауын, рұқсаттарды қолдануын және жарамсыз кірісті дұрыс қабылдамауын тексеру. StudySubmit бос пароль, белгісіз логин, токенсіз сұрау, студенттің әкімшілік әрекеті, бөгде файлға қол жеткізу және жарамсыз файл түрі сияқты жағдайларды тексереді. Bandit Python кодын статикалық талдайды, ал API сынақтары нақты жауап пен рұқсат шекарасын өлшейді."),
    ("pytest құралын не үшін қолданамыз?",
     "pytest автоматты тексерістерді жинайды және орындайды, ал fixture әр сынаққа басқарылатын бастапқы күй береді. StudySubmit TestClient және уақытша SQLite көшірмесі арқылы GET, POST, авторизация, валидация және бағалау регрессиясын тексереді. JUnit нәтижені машиналық оқуға ыңғайлы түрде, coverage орындалған жолдардың үлесін сақтайды."),
    ("CI/CD жүйесі бағдарламалық жобаның сапасына қалай әсер етеді?",
     "Бірдей тексеріс өзгеріс сайын қайталанып, нәтижелері ортақ артефакт ретінде сақталады. StudySubmit workflow сынақ, coverage, Bandit, Docker құрастыру және артефакт жүктеу кезеңдерін көрсетеді. Бұл регрессияны ерте табуға мүмкіндік береді. Қашықтағы орындау мәртебесін нақты GitHub Actions іске қосылымы ғана растайды."),
    ("Автоматтандырылған тестілеудің шектеулері қандай?",
     "Тест авторы қарастырған сценарийлер ғана дәлелденеді. Қамту жоғары болғанда да жетіспейтін assert, сирек жүктеме немесе интерфейс қолайлылығы жасырын қалуы мүмкін. StudySubmit API сынағына браузердегі нақты жұмыс ағыны, мобильдік көрініс және сақталған Locust өлшемдері қосылады. Өнімдік ортадағы мінез-құлық бөлек бақылауды қажет етеді."),
    ("Жүйе жүктемеге шыдамаса, қандай архитектуралық өзгерістер ұсынуға болады?",
     "Алдымен кідірістің дерекқорда, желіде, парольді есептеуде немесе қолданбада пайда болатынын өлшеу керек. StudySubmit дерекқор байланысын Argon2 жұмысына дейін қайтарды және байланыс пулын реттеді. Келесі қадам ретінде сұрауларды оңтайландыру, индекстерді тексеру, қайталанатын оқуды кэштеу, фондық өңдеуді кезекке бөлу және жазу бәсекесі тұрақты өссе көп пайдаланушылы дерекқорды бағалау ұсынылады."),
    ("Тестілеу нәтижелерін құжаттаудың маңызы неде?",
     "Құжаттама сценарийдің орындалуын қайталауға және әр нұсқаның нәтижесін салыстыруға мүмкіндік береді. StudySubmit күтілген және нақты HTTP кодтарын, жауап үзінділерін, SQLite алдындағы және кейінгі күйін, Locust сандарын және бастапқы есептерді сақтайды. Осылайша 182 қате шыққан бұрынғы өлшем мен нөл қате шыққан кейінгі өлшемнің қайсысы қандай жағдайда алынғаны анық көрінеді."),
]


def read(path):
    file = ROOT / path
    return json.loads(file.read_text(encoding="utf-8", errors="replace")) if file.is_file() else None


def new_document(number, theme):
    document = Document()
    section = document.sections[0]
    section.header.paragraphs[0].text = f"StudySubmit. №{number} зертханалық жұмыс"
    document.core_properties.author = "StudySubmit"
    document.core_properties.title = f"№{number} зертханалық жұмыс. StudySubmit"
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
    readme = (PROJECT / "README.md").read_text(encoding="utf-8", errors="replace")
    author = re.search(r"^- \*\*Автор\*\* (.+)$", readme, re.M)
    group = re.search(r"^- \*\*Топ\*\* (.+)$", readme, re.M)
    para = document.add_paragraph(
        f"Орындаған {author.group(1) if author else '____________________________'}\n"
        f"Тобы {group.group(1) if group else '_________________________________'}\n"
        "Тексерген _________________________________"
    )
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
    paragraph.paragraph_format.keep_together = len(value.splitlines()) < 14
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(value)
    run.font.name = "Courier New"
    run.font.size = Pt(9)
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
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_before = Pt(3)
                paragraph.paragraph_format.space_after = Pt(3)
                for run in paragraph.runs:
                    run.font.size = Pt(10)


def evidence(filename, baseline=None):
    path = ROOT / "final" / filename
    if path.is_file():
        return path, "Қорытынды тексеріс"
    return ROOT / (baseline or "lab8/" + filename), "Бұрынғы сақталған тексеріс"


def evidence_json(filename, baseline=None):
    path, stage = evidence(filename, baseline)
    return (json.loads(path.read_text(encoding="utf-8", errors="replace")), stage) if path.is_file() else ([], stage)


def figure(document, path, title, explanation, *, width=6.0):
    if not path.is_file():
        return False
    number = getattr(figure, "number", 0) + 1
    figure.number = number
    document.add_picture(str(path), width=Inches(width))
    image = document.paragraphs[-1]
    image.paragraph_format.keep_with_next = True
    image.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption = document.add_paragraph(f"{number}-сурет. {title}", style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.keep_with_next = True
    document.add_paragraph(explanation)
    return True


def screenshot(document, filename, title, explanation, *, width=6.0):
    return figure(document, ROOT / "final/screenshots" / filename, title, explanation, width=width)


def archive_graph(document, filename, title, explanation, *, width=5.8):
    figure(document, ROOT / "graphs" / filename, title, explanation, width=width)


def functions(path, *names):
    source = (PROJECT / path).read_text(encoding="utf-8", errors="replace")
    by_name = {
        node.name: ast.get_source_segment(source, node)
        for node in ast.walk(ast.parse(source))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    return "\n\n".join(by_name[name] for name in names if name in by_name)


def testing_numbers():
    junit = ROOT / "final/junit.xml"
    coverage = ROOT / "final/coverage.xml"
    stage = "Қорытынды тексеріс"
    if not (junit.is_file() and coverage.is_file()):
        junit = ROOT / "lab8/junit.xml"
        coverage = ROOT / "lab8/coverage.xml"
        stage = "Бұрынғы сақталған тексеріс"
        if not (junit.is_file() and coverage.is_file()):
            return None
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    root = etree.parse(junit, parser).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    totals = {key: sum(float(suite.get(key, 0)) for suite in suites)
              for key in ("tests", "failures", "errors", "skipped", "time")}
    percent = float(etree.parse(coverage, parser).getroot().attrib["line-rate"])
    unsuccessful = int(totals["failures"] + totals["errors"])
    return stage, int(totals["tests"]), unsuccessful, int(totals["skipped"]), percent, totals["time"]


def numbers_table(document):
    numbers = testing_numbers()
    if numbers is None:
        document.add_paragraph("JUnit және coverage бастапқы артефактілері қолжетімсіз.")
        return
    stage, total, bad, skipped, covered, time = numbers
    table(document, ["Тексеру кезеңі", "Барлығы", "Сәтті", "Сәтсіз", "Өткізілген", "Қамту", "Мерзім"],
          [(stage, total, total - bad - skipped, bad, skipped, f"{covered:.1%}", f"{time:.2f} с")])


def research(document):
    document.add_heading("Пәндік аймақ", 1)
    paragraphs(document,
        "StudySubmit — университет тапсырмаларын таратуға, жұмыс файлдарын қабылдауға және бағаларды тіркеуге арналған оқу жүйесі. Студент тапсырманы және бағасын көреді, жұмысын жүктейді. Оқытушы пән мен топқа тапсырма жариялап, жұмысты тексереді, критерий бойынша баға береді немесе жұмысты түзетуге қайтарады. Әкімші пайдаланушыларды, пәндер мен топтарды басқарады және тексеру есептеріне қол жеткізеді.",
        "Streamlit браузер интерфейсін береді. Requests HTTP сұрауларын FastAPI қызметіне жеткізеді. SQLModel және SQLAlchemy SQLite транзакцияларын басқарады. Docker Compose backend пен frontend қызметтерін байланыстырады және оқу деректерін томда сақтайды.")


def git_table(document):
    git = subprocess.run(
        ["git", "log", "-6", "--format=%h%x09%ad%x09%s", "--date=short"],
        cwd=PROJECT, check=True, capture_output=True, text=True,
    )
    rows = [line.split("\t", 2) for line in git.stdout.splitlines() if line]
    table(document, ["Коммит", "Күні", "Сипаттамасы"], rows)


def terminal(document, name, title, explanation):
    if not screenshot(document, name, title, explanation):
        document.add_paragraph("Терминалдың осы көрінісі түсірілімдер жинағында жоқ. Тексеру нәтижесі кестеде және сақталған журналда көрсетілген.")


def lab7():
    figure.number = 0
    document = new_document(7, "Автоматтандырылған компоненттік тестілеу және жобаны кешенді қорғау")
    document.add_heading("1. Жұмыстың мақсаты", 1)
    paragraphs(document, "StudySubmit жүйесін жергілікті ортада орналастыру, негізгі HTTP маршруттарын TestClient арқылы тексеру, қауіпсіздік аудитінің нәтижесін құжаттау және толық оқу жұмыс ағынын браузерде көрсету.")
    research(document)
    document.add_heading("2. Архитектура және деректер моделі", 1)
    archive_graph(document, "architecture.png", "StudySubmit сәулеті", "Браузер Streamlit қызметіне, Streamlit HTTP арқылы FastAPI қызметіне қосылады. SQLModel SQLite қорындағы деректі оқиды және жаңартады.")
    archive_graph(document, "er.png", "SQLite дерекқорының ER диаграммасы", "Тапсырма пәнге, топқа және оқытушыға тиесілі. Жұмыс студентке және тапсырмаға, баға тапсырылған жұмысқа байланысады. Қазіргі бағалау сценарийінің толық дерек анықтамалары SQLModel кодында берілген.")
    document.add_heading("3. Файлдар құрылымы және стек", 1)
    table(document, ["Файл немесе бума", "Қызметі"], [
        ("app/main.py, app/routers/", "FastAPI баптауы және HTTP маршруттары"),
        ("app/database/, app/security/", "Модельдер, транзакциялар, токен және рұқсат тексеру"),
        ("app/frontend/", "Streamlit беттері, интерфейс компоненттері және визуал активтер"),
        ("tests/, scripts/", "pytest, TestClient, интеграция, оқу деректері және есеп құрастыру"),
        ("docker-compose.yml, Dockerfile*", "Қызметтер, желі, SQLite томы және тәуелділіктер"),
        (".github/workflows/test.yml", "Автоматты сынақ, қауіпсіздік және контейнер құрастыру"),
        ("reports/, docs/", "Нақты тексеріс артефактілері және қорғау құжаттары"),
    ])
    paragraphs(document, "Қосымша құралдар: Locust жүктемені, Bandit статикалық қауіпсіздікті, pytest-cov код қамтуын өлшейді. Git өзгерістердің жергілікті тарихын сақтайды.")
    document.add_heading("4. Негізгі GET және POST сынақтары", 1)
    code(document, functions("tests/test_api.py", "test_items_get", "test_items_create"))
    document.add_heading("TestClient және оқшауланған дерекқор", 2)
    code(document, "from fastapi.testclient import TestClient\n\n" + functions("tests/conftest.py", "client"))
    paragraphs(document,
        "GET сынағында студенттің токені қолданылады. 200 күйі және алты оқу тапсырмасы тексеріледі. POST сынағында оқытушы токені мен жарамды тапсырма дерегі беріледі. 201 күйі объект жасалғанын, атаудың сәйкестігі жауап денесінің келісімге сай екенін көрсетеді.",
        "Fixture қолданбаның дерекқор тәуелділігін уақытша SQLite сессиясымен алмастырады. Әр сынаққа бастапқы көшірме дайындалып, TestClient жабылған соң тәуелділік қалпына келеді. Сынақ деректері жұмыс қорына жазылмайды.")
    table(document, ["Сценарий", "Күтілетін жауап", "Мақсаты"], [
        ("GET /items", 200, "Студент өз тобының тапсырмаларын алады"),
        ("POST /items", 201, "Оқытушы тапсырманы жасайды"),
        ("POST /items, бос JSON", 422, "Міндетті өрістер тексеріледі"),
    ])
    numbers_table(document)
    terminal(document, "terminal-pytest.png", "pytest және coverage терминалда", "Жобаның нақты сынақтары жеке псевдотерминалда орындалды. Өткен сынақ саны, орындалу мерзімі және қамту жолы көрсетілген.")
    document.add_heading("5. AI көмегімен қауіпсіздік аудиті", 1)
    paragraphs(document, "Кодты талдау рөлдерге, файлға иелік ету ережесіне, тіркеу валидациясына, SQL параметрлеуіне және қателердің құпиялылығына бағытталды. Bandit есебі мен HTTP нәтижелері код шолуын толықтырады.")
    table(document, ["Ақау немесе тәуекел", "Түзету", "Қайта тексеру"], [
        ("«Енгізілген деректерді тексеріңіз» ортақ хабарламасы", "API өріс пен қате себебін қазақша береді. Интерфейс әр өрістің талабын көрсетеді.", "Жарамсыз email, әлсіз пароль, бос аты және топ"),
        ("Бір email-ды қайта жіберу", "Қайталанған тіркелгі серверде бөлек өңделеді.", "Қайталама тіркеу және нақты хабарлама"),
        ("Шекарадан асатын критерий балы", "Әр салмақ серверлік схема арқылы шектеледі. Жалпы ұпай сомадан есептеледі.", "Шектік мән, рұқсат және журналдағы нәтиже"),
        ("Бөтен файлға қатынау", "Жұмыс иесі, оқытушының тобы және жүктеменің пішімі серверде тексеріледі.", "Жүктеу және рұқсат сынақтары"),
        ("SQLAlchemy QueuePool күту шегі", "Argon2 жұмысына дейін байланыс босатылды және пул баптауы жаңартылды.", "Бұрын сақталған 100 пайдаланушыны қайта сынау"),
    ])
    paragraphs(document, "Codex аудитінің бастапқы сұрауы, тексерілген файлдар, кодтың бұрынғы және түзетілген үзінділері, HTTP айғақтары және Git сілтемелері docs/AI_Code_Audit_KZ.md құжатында берілген. Testing Control Center ішінде сол аудит жеке қойындыда ашылады.")
    bandit, scan_stage = evidence_json("bandit.json")
    if isinstance(bandit, dict):
        paragraphs(document, f"{scan_stage}. Bandit app бумасынан {len(bandit.get('results', []))} ескерту тіркеді.")
    document.add_heading("6. Docker, Swagger және Git", 1)
    code(document, "docker compose up --build -d --wait\ndocker compose ps\ngit log --oneline")
    paragraphs(document, "Docker Compose екі қызметті жеке контейнерге іске қосады. Healthcheck қызметтің сұрауға жауап беруін бақылайды. SQLite томы контейнер қайта жасалғанда деректі сақтайды.")
    terminal(document, "terminal-docker-start.png", "Docker Compose қызметтерін іске қосу", "Псевдотерминал Docker Compose командаларының нақты шығысын көрсетеді.")
    terminal(document, "terminal-docker-ps.png", "docker compose ps нәтижесі", "Кестеден backend пен frontend күйлері және порттары тексеріледі.")
    screenshot(document, "12-swagger.png", "FastAPI Swagger", "Маршруттар мен сұрау денелерінің схемаларын OpenAPI интерфейсінен тексеруге болады.")
    git_table(document)
    paragraphs(document, "Кесте есеп құрастырылған сәттегі Git тарихынан алынды. README оқу ортасын іске қосу, деморежимге кіру, pytest орындау және Swagger ашу тәртібін сипаттайды.")
    document.add_heading("7. Соңғы интерфейс және оқу жұмыс ағыны", 1)
    exhibits = [
        ("01-landing-desktop.png", "StudySubmit басты беті", "Платформаның мүмкіндіктері мен рөлдерге кіру сілтемелері көрсетілген."),
        ("03-registration.png", "Студентті тіркеу", "Форма пароль талабын көрсетіп, жаңа тіркелгіні студент рөліне жатқызады."),
        ("10-student.png", "Студенттің шолуы", "Шолу тапсырмалар, мерзімдер және үлгерім туралы серверден алынған деректі көрсетеді."),
        ("04-teacher.png", "Оқытушының шолуы", "Оқытушы тапсырмалар мен тексерілетін жұмыстарға осы жерден өтеді."),
        ("08-admin.png", "Әкімші панелі", "Пайдаланушылар мен пәндерді басқару және Testing Control Center бөлімдері көрсетілген."),
        ("05-assignment.png", "Тапсырма жасау", "Оқытушы пәнді, топты, сипаттаманы және мерзімді таңдап, тапсырманы жариялайды."),
        ("06-submission.png", "Студенттің файл жіберуі", "Студент тапсырманы ашып, жұмыс файлын жүктейді. Файл серверде тапсырмамен байланысады."),
        ("07-grade.png", "Жұмысты критерий бойынша бағалау", "Критерийлерден есептелген ұпай және оқытушы пікірі сақталады."),
        ("13-student-grade-journal.png", "Студенттің бағалар журналы", "Оқытушы сақтаған баға мен кері байланыс студенттің журналында көрінеді."),
    ]
    missing = [title for name, title, explanation in exhibits if not screenshot(document, name, title, explanation)]
    if missing:
        paragraphs(document, "Қорытынды түсірілімі қолжетімсіз көріністер — " + ", ".join(missing) + ".")
    document.add_heading("8. Қорытынды", 1)
    paragraphs(document, "StudySubmit жүйесінің негізгі API келісімі оқшауланған fixture және нақты HTTP арқылы тексерілді. Тіркеу қатесінің себебі жеке өріс деңгейінде көрсетіліп, рөл шекарасы серверде сақталды. Оқу сценарийі тапсырма жасаудан бағалар журналын ашуға дейін қаралды. Docker екі қызметті ортақ нұсқаулық бойынша іске қосуға мүмкіндік береді. Артефактілер pytest, Bandit, Docker және браузер нәтижелерін қайта тексеруге жеткілікті дерек береді.")
    document.save(PROJECT / "docs/Lab_07_Report.docx")


def section(document, number, name, goal, requirement, execution, tools):
    document.add_heading(f"{number}. {name}", 1)
    table(document, ["Тармақ", "Сипаттама"], [
        ("Мақсат", goal), ("Талап", requirement), ("Орындалуы", execution), ("Құралдар", tools),
    ])


def short_json(value, *, max_length=1600):
    if value is None:
        return "∅"
    if isinstance(value, str):
        return value
    text = json.dumps(value, ensure_ascii=False, indent=2)
    if len(text) <= max_length:
        return text
    if isinstance(value, list):
        return json.dumps(value[:1], ensure_ascii=False, indent=2) + f"\n… барлығы {len(value)} элемент"
    return text[:max_length] + "\n… толық дене JSON есебінде"


def readable_code(document, text):
    code(document, "\n".join(
        segment for line in text.splitlines()
        for segment in (wrap(line, 88, subsequent_indent="    ", replace_whitespace=False,
                             drop_whitespace=False) if len(line) > 88 else [line])
    ))


def record_cell(value):
    if value is None:
        return "∅"
    if isinstance(value, list):
        return ", ".join(map(str, value))
    if isinstance(value, dict):
        return "\n".join(f"{key} = {record_cell(item)}" for key, item in value.items())
    return str(value)


def api_section(document):
    section(document, 2, "REST API интеграциясы",
            "Клиент пен сервердің HTTP келісімін тексеру.",
            "GET, POST, PUT, DELETE, бос дене, қате JSON, жоқ жазба және токенсіз сұрау.",
            "Жергілікті HTTP қызметіне нақты сұраулар жіберіліп, күтілген және нақты кодтар, JSON денелері және қорытынды нәтижелер жазылды.",
            "FastAPI, Requests, Swagger, SQLite.")
    code(document, "python -m scripts.integration\n" + functions("scripts/integration.py", "check"))
    rows, stage = evidence_json("api.json")
    if not rows:
        paragraphs(document, "HTTP нәтижесінің бастапқы файлы қолжетімсіз.")
        return
    table(document, ["Пәрмен", "Сценарий", "Күтілді", "Нақты", "Нәтиже"], [
        (f'{row["method"]} {row["endpoint"]}',
         "Жалпы HTTP келісімі" if number < 5 else {
             5: "Жарамсыз өріс", 6: "Бос JSON", 7: "Қате JSON", 8: "Токенсіз",
         }.get(number, "Қосымша тексеріс"),
         row["expected"], row["actual"], row["result"])
        for number, row in enumerate(rows)
    ])
    paragraphs(document, f"{stage}. Төмендегі денелер нәтиже JSON файлынан алынды. Ұзын жауаптардың үзіндісі көрсетілген.")
    for index, row in enumerate(rows, 1):
        document.add_heading(f'{index}. {row["method"]} {row["endpoint"]}', 2)
        readable_code(document, f'Сұрау\n{short_json(row.get("request"), max_length=600)}\n\n'
                      f'Жауап HTTP {row["actual"]}\n{short_json(row.get("response"), max_length=750)}')
    screenshot(document, "12-swagger.png", "Swagger API беті", "Swagger нақты қызмет маршруттарын, параметрлерін және жауап схемаларын көрсетеді.")
    paragraphs(document, "Талдау. Синтаксис бұзылса сервер 400, схемаға сай келмейтін JSON үшін 422 қайтарады. 204 жауаптың денесі бос. PUT тексерісі күй кодымен бірге өзгертілген атауды салыстырады.",
               "Қорытынды. Кестедегі HTTP келісімі оң және теріс сценарийлермен тексерілді. Толық жауап денелері API JSON есебінде сақталған.")


def db_section(document):
    section(document, 3, "Дерекқор транзакциялары",
            "SQLite операцияларының нәтижесін және кері қайтарылған күйдің тұтастығын тексеру.",
            "CONNECT, INSERT, SELECT, UPDATE, DELETE, COMMIT және ROLLBACK.",
            "Оқшауланған оқу қорында операция алдындағы және кейінгі күй сақталды. Міндетті атаусыз топ енгізіліп, SQLite шектеуі әдейі іске қосылды.",
            "SQLite, SQLModel, SQLAlchemy, Python.")
    code(document, "python -m scripts.integration\n\n"
                   "session.add(Group(name=\"Pending\"))\n"
                   "session.flush()\n"
                   "session.add(Group())\n"
                   "try:\n"
                   "    session.flush()\n"
                   "except IntegrityError:\n"
                   "    session.rollback()\n"
                   "    after = group_names()")
    rows, stage = evidence_json("database.json")
    if rows:
        table(document, ["Операция", "Алдындағы күй", "Кейінгі күй", "Нәтиже"], [
            (row["operation"], record_cell(row.get("before")), record_cell(row.get("after")), row["result"])
            for row in rows
        ])
        paragraphs(document, f"{stage}. CONNECT кезінде SELECT 1 орындалды. INSERT уақытша топты қосты, COMMIT оны бекітті. SELECT жазбаны оқыды, UPDATE атауды өзгертті, DELETE жазбаны жойды.")
    screenshot(document, "terminal-integration.png", "Интеграциялық тексеріс терминалда", "HTTP және дерекқор тексерістерінің нақты орындалу қорытындысы көрсетілген.")
    paragraphs(document, "Талдау. «Pending» жазбасы сессия ішінде көрінді. Атаусыз топты flush еткенде NOT NULL шектеуі IntegrityError шығарды. ROLLBACK орындалып, соңғы тізім бастапқы күймен салыстырылды.",
               "Қорытынды. Қате транзакцияның алдыңғы бекітілмеген өзгерісін бірге қайтарды және сынақ қорында бөгде топ қалмады.")


def load_section(document):
    section(document, 4, "Жүктемелік тестілеу",
            "Пайдаланушы саны өзгергенде жауап уақытын, сәтті өткізу қабілетін, қате үлесін және ресурсты салыстыру.",
            "5 пайдаланушыға 60 секунд, 20 пайдаланушыға 120 секунд, 50 және 100 пайдаланушыға 180 секунд.",
            "Бұрын сақталған Locust нәтижелері негізгі салыстыру ретінде алынды. QueuePool түзетуінен кейінгі 100 пайдаланушы сынағы бөлек көрсетілді.",
            "Locust, psutil, Uvicorn, CSV, JSON.")
    code(document, "python -m scripts.load\npython -m scripts.load_summary")
    paragraphs(document, "Бұл пәрмендер бастапқы сынақты қайталайды. Сақталған кезеңнің 50 және 100 пайдаланушы өлшемдерін жаңа браузер, pytest және HTTP тексерістерінен бөлек қарау керек. Locust жауап уақытын және сұрауларды тіркеді. psutil жергілікті Uvicorn үдерісінің орташа CPU пайызын және ең жоғары RSS жадын өлшеді.")
    loads, _ = evidence_json("load/summary.json")
    if loads:
        table(document, ["Адам", "Мерзім", "Орташа / P50 / P95, мс", "RPS / сәтті RPS", "Сұрау / қате", "Қате, %"], [
            (row["Users"], f'{row["Duration (s)"]} с',
             f'{row["Average (ms)"]} / {row["Median (ms)"]} / {row["P95 (ms)"]}',
             f'{row["RPS"]} / {row["Throughput (success/s)"]}', f'{row["Requests"]} / {row["Failures"]}',
             f'{row["Error (%)"]:.2f}')
            for row in loads
        ])
        table(document, ["Пайдаланушы", "CPU орташа, %", "RAM шыңы, MiB"], [
            (row["Users"], row["CPU avg (%)"], row["RAM max (MiB)"]) for row in loads
        ])
    metrics = [
        ("response-time.png", "Response Time", "График жүктеме өскен кезде кідірістің, әсіресе P95-тің қалай өзгергенін көрсетеді."),
        ("throughput.png", "Throughput", "Сәтті жауаптардың секундтық саны 50 пайдаланушыға дейін өсті. 100 пайдаланушы сынағында байланыс күтуі оны төмендетті."),
        ("error-rate.png", "Error Rate", "Алғашқы үш сценарийде қате тіркелмеген. Алғашқы 100 пайдаланушы сынағында қате үлесі өсті."),
        ("cpu.png", "CPU Usage", "CPU пайызы тек жергілікті Uvicorn үдерісі үшін өлшенді. Ресурс диаграммасы жүктеме профилін толықтыруға арналған."),
        ("ram.png", "Memory Usage", "RAM графигі әр сценарийдегі Uvicorn RSS шыңын MiB бірлігімен көрсетеді."),
    ]
    for name, title, explanation in metrics:
        archive_graph(document, name, title, explanation, width=4.6)
    repeated, _ = evidence_json("load/retest/summary.json")
    if repeated and len(loads) >= 4:
        baseline = loads[-1]
        retest = repeated[0]
        document.add_heading("QueuePool ақауы және қайта тексеру", 2)
        paragraphs(document, "SQLite-пен жұмыс істейтін SQLAlchemy пулының бос байланысын күткен сұраулар күту шегінен асты. Кіру кезінде Argon2 есептеуі орындалып жатқанда дерекқор байланысын ұзақ ұстамау үшін сессия ертерек босатылды және пул баптауы реттелді.")
        table(document, ["100 пайдаланушы", "Сұрау", "Қате", "Қате, %", "P95, мс", "Сәтті сұрау/с"], [
            (name, row["Requests"], row["Failures"], f'{row["Error (%)"]:.2f}', row["P95 (ms)"], row["Throughput (success/s)"])
            for name, row in (("Түзетуге дейін", baseline), ("Түзетуден кейін", retest))
        ])
    document.add_heading("Жүктеме нәтижесін талдау", 2)
    paragraphs(document, "Нұсқаулықтағы төрт талдау сұрағының мәтіні қолжетімсіз. Төменде сол тапсырманың өлшемдеріне сүйенген төрт талдау тармағы берілген.")
    findings = [
        ("50 және 100 пайдаланушыны қалай салыстыруға болады?",
         "Алғашқы өлшемде 50 пайдаланушыға 7 641 сұрау және 1 000 мс P95 тиесілі. 100 пайдаланушыда 182 қате шықты, P95 36 секундқа жетті. 100 пайдаланушыны қайта тексергенде P95 3,2 секундқа түсіп, 7 967 сұрау сәтті аяқталды."),
        ("Өткізу қабілеті мен жауап уақыты бірге не көрсетті?",
         "50 пайдаланушыда секундына 42,88 сәтті сұрау болған. Бастапқы 100 пайдаланушыда бұл 3,24-ке түсті. Қате үлесі, P95 және сәтті өткізу қабілеті қатар өзгергенде, жүктеменің шектеуге тірелгені айқын көрінеді."),
        ("CPU мен RAM нәтижелерін қалай оқу керек?",
         "50 пайдаланушыда CPU орташа 67,29%, RAM шыңы 764,39 MiB болды. Алғашқы 100 пайдаланушыда CPU 20,46%-ға түсті, ал RAM 985,52 MiB-қа өсті. Бұл күту құбылысымен үйлеседі. Себеп ретінде QueuePool мәнін сервер журналындағы қате тікелей растайды."),
        ("Келесі қандай өзгерісті және тексерісті жоспарлауға болады?",
         "Кіру сұрауларын тұрақты оқу ағынынан ажыратып өлшеу, пулдың бос байланысын және SQLite жазу кідірісін бақылау қажет. Тұрақты жоғары жазу жүктемесі болса, көп пайдаланушылы дерекқорды оқшауланған сынақта бағалауға болады."),
    ]
    for question, answer in findings:
        document.add_heading(question, 3)
        paragraphs(document, answer)
    smoke, _ = evidence_json("load-smoke.json")
    if smoke:
        summary = smoke[-1]
        paragraphs(document, f"Соңғы нұсқаның жедел өлшемі. Бес пайдаланушы және 20 секунд. {summary['Сұрау']} сұрау, {summary['Қате']} қате, P95 {summary['P95 (мс)']} мс. Бұл қысқа сынақ мұрағатталған 100 пайдаланушы сценарийімен теңестірілмейді.")
    screenshot(document, "19-testing-load.png", "Testing Control Center жүктеме бөлімі", "Бұл экран сақталған Locust өлшемдерінен бұрынғы және қайта орындалған 100 пайдаланушы сынағын салыстырады.")
    paragraphs(document, "Қорытынды. Қайта тексерілген сценарийде қате саны нөл болды. Бұл оқу ортасындағы нақты үш минуттық өлшем, сондықтан өндірістік қуат немесе кепілдік ретінде қолданылмайды.")


def security_section(document):
    section(document, 5, "Қауіпсіздік тестілеуі",
            "Кіріс дерегін, аутентификацияны, рөлді, файлға қатынауды және құпия ақпараттың шықпауын тексеру.",
            "Бос пароль, қате логин, авторизациясыз сұрау, жарамсыз дерек және студенттің әкімші әрекеті міндетті.",
            "Жергілікті HTTP сценарийлері орындалды. pytest бөгде ресурс, файл көлемі мен сигнатурасы, жауап денесі және журнал шекарасын қамтиды. Bandit қолданба кодын статикалық талдайды.",
            "Requests, pytest, Bandit, FastAPI.")
    code(document, "python -m scripts.final_checks\n"
                   "bandit -r app -f json -o reports/final/bandit.json")
    code(document, "\n".join(functions("scripts/final_checks.py", "check").splitlines()[:8]))
    rows, stage = evidence_json("security.json")
    if rows:
        table(document, ["Сценарий", "Күтілген HTTP", "Нақты HTTP", "Қорытынды"], [
            (row.get("Сценарий", row.get("scenario", "")),
             row.get("Күтілген HTTP") if row.get("Күтілген HTTP") is not None else "Тікелей тексерілді",
             row.get("Нақты HTTP") if row.get("Нақты HTTP") is not None else "HTTP коды қолданылмайды",
             row["result"])
            for row in rows
        ])
        paragraphs(document, f"{stage}. Кесте нақты жауаптардан құрастырылды. Толық жауаптар reports/final/security.json файлында берілген.")
    else:
        paragraphs(document, "Қорытынды HTTP қауіпсіздік кестесінің бастапқы файлы қолжетімсіз.")
    bandit, bandit_stage = evidence_json("bandit.json")
    if isinstance(bandit, dict):
        paragraphs(document, f"{bandit_stage}. Bandit нәтижесіндегі анықталған ескерту саны — {len(bandit.get('results', []))}.")
    screenshot(document, "terminal-security-verified.png", "Қауіпсіздік пен Bandit тексерісі", "Бұл түсірілім орындалған бағдарламалық тексерістердің нәтижесін көрсетеді.")
    screenshot(document, "15-registration-validation.png", "Тіркеу дерегін тексеру", "Жарамсыз өрістің нақты себебі формада қазақ тілінде көрсетіледі.")
    paragraphs(document,
        "Талдау. Токенсіз клиентке 401, рөлі жеткіліксіз пайдаланушыға 403 қайтарылады. Формат пен файл сигнатурасы файл мазмұнын жарамды деп қабылдаудан бұрын тексеріледі. SQLModel сүзгілері дерек мәндерін параметр ретінде береді. Traceback, құпиясөз және токен қайтарылатын қате денесінде болмауы тиіс.",
        "Қорытынды. HTTP нәтижелері рөлдер мен кіріс шекараларын, pytest жұмысқа иелік ету және файл сценарийлерін тексереді. Статикалық есеп нақты сұрау нәтижелерімен бірге бағаланады.")


def automated_section(document):
    section(document, 6, "Автоматтандырылған сынақтар",
            "Қалыпты, шекаралық және қате сценарийлерді қайталанатын түрде орындау.",
            "pytest нәтижесін, код үлгісін, қамту пайызын, орындалу мерзімін және нақты түсірілімді көрсету.",
            "Оқшауланған SQLite fixture қолданылып, API, дерекқор, қауіпсіздік және бағалау тесттері орындалды. JUnit және coverage есептері сақталды.",
            "pytest, pytest-cov, FastAPI TestClient, SQLite.")
    code(document, "python -m pytest -v --cov=app --junitxml=reports/final/junit.xml\n"
                   "docker compose exec -T backend python -m pytest -v")
    code(document, functions("tests/test_api.py", "test_items_get", "test_items_validation"))
    table(document, ["Сценарий санаты", "StudySubmit тексерісінің мысалы"], [
        ("Қалыпты", "GET /items тапсырмаларды қайтарады, жарамды POST 201 береді."),
        ("Шекаралық", "Критерийдің жоғарғы шегі және 100 балдық жиынтық қабылданады."),
        ("Қате", "Шектен асқан критерий және бос JSON серверде қабылданбайды."),
        ("Интеграциялық", "Тексерілген жұмыс бағасы студенттің журналында көрсетіледі."),
    ])
    numbers_table(document)
    terminal(document, "terminal-pytest.png", "Қорытынды pytest іске қосылымы", "Нақты сынақ нәтижесі мен тармақтардың қамту қорытындысы терминалдан алынған.")
    screenshot(document, "09-testing-center.png", "Testing Control Center", "Әкімші бөлімінде нәтижелер бастапқы тексеріс артефактілерінен көрсетіледі.")
    paragraphs(document, "Талдау. JUnit сынақ саны мен ұзақтығын береді. Coverage жол қамтуын өлшейді, сондықтан пайызды сценарий нәтижесі және браузер тексерісімен бірге оқу қажет.",
               "Қорытынды. Қайталанатын сынақтар бағалау, рұқсат және API келісіміндегі регрессияны ерте байқауға арналған.")


def github_link(document, url):
    paragraph = document.add_paragraph()
    relation = paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), relation)
    run = OxmlElement("w:r")
    appearance = OxmlElement("w:rPr")
    style = OxmlElement("w:rStyle")
    style.set(qn("w:val"), "Hyperlink")
    appearance.append(style)
    run.append(appearance)
    text = OxmlElement("w:t")
    text.text = "GitHub Actions іске қосылымын ашу"
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def ci_section(document):
    section(document, 7, "GitHub Actions және CI/CD",
            "Тексерістерді репозиторий өзгерісі кезінде қайталау және нәтижені артефакт ретінде сақтау.",
            "Толық workflow, кезең түсіндірмесі, Docker құрастыру және нақты қашықтағы мәртебе.",
            "Workflow push және pull_request үшін дайындалды. Жергілікті Compose пен pytest тексерістері бөлек жүргізілді.",
            "GitHub Actions, Python, pytest, Bandit, Docker Compose.")
    paragraphs(document, "Төменде есеп дайындалған сәттегі .github/workflows/test.yml файлының толық мазмұны берілген.")
    code(document, (PROJECT / ".github/workflows/test.yml").read_text(encoding="utf-8", errors="replace").strip())
    table(document, ["Кезең", "Міндеті"], [
        ("Checkout және Setup Python", "Репозиторийді алып, жұмыс ортасын және Python нұсқасын белгілейді."),
        ("Install dependencies", "Жоба тәуелділіктерін requirements.txt арқылы орнатады."),
        ("pytest және coverage", "Тексеріс нәтижелерін мәтін, JUnit XML және coverage есебі ретінде сақтайды."),
        ("Bandit", "Қолданба кодын статикалық тексеріп, JSON есебін жазады."),
        ("Docker құрастыру", "Құрастырудың автоматты ортада орындалуын тексереді."),
        ("Upload artifacts", "Сақталған тексеру нәтижелерін GitHub Actions артефактілеріне жүктейді."),
    ])
    action, _ = evidence_json("github-actions.json")
    if isinstance(action, list) and action:
        action = action[0]
    if isinstance(action, dict):
        url = action.get("url") or action.get("html_url") or ""
        status = action.get("conclusion") or action.get("state") or action.get("status") or "күйі белгісіз"
        paragraphs(document, f"Қашықтағы іске қосылымның тіркелген күйі — {status}.")
        commit = action.get("head_sha") or action.get("headSha") or action.get("sha") or action.get("commit")
        if commit:
            paragraphs(document, f"Тексерілген код коммиті — {commit[:12]}.")
        if url.startswith("https://github.com/"):
            github_link(document, url)
    else:
        paragraphs(document, "Қашықтағы мәртебе. GitHub Actions іске қосылымы расталмаған. Жергілікті Docker нәтижесі қашықтағы workflow күйінің дәлелі ретінде пайдаланылмайды.")
    paragraphs(document, "Windows runner үш іске қосу скриптін cmd.exe арқылы орындады. Docker пәрмендері бақыланатын үлгімен тексерілді. Windows Docker Desktop арқылы іске қосу бөлек тексерісті талап етеді.")
    screenshot(document, "github-actions.png", "GitHub Actions нақты іске қосылымы", "Іске қосылым күйі жарияланған репозиторийдегі workflow бетінен алынған.")
    screenshot(document, "terminal-docker-ps.png", "Docker қызметтерінің жергілікті күйі", "Жергілікті ортада backend пен frontend қызметтерінің күйі және порттары тексерілді.")
    paragraphs(document, "Қорытынды. Жергілікті тексерістер мен GitHub Actions нәтижесін әр нұсқаның Git коммиті бойынша салыстыруға болады. Алғашқы Linux іске қосылымындағы импорт қатесі pytest модульдік шақыруына көшу арқылы түзетілді.")


def lab8():
    figure.number = 0
    document = new_document(8, "Ақпараттық жүйені интеграциялық, жүктемелік және қауіпсіздік бойынша кешенді тестілеу")
    document.add_heading("Жұмыстың мақсаты", 1)
    paragraphs(document, "StudySubmit компоненттерінің өзара әрекетін тексеру, нақты HTTP және SQLite операцияларын өлшеу, жүктеме мен қауіпсіздік нәтижелерін талдау және қайталанатын CI тексерісін дайындау.")
    research(document)
    section(document, 1, "Жүйе архитектурасы",
            "Алты компоненттің шекарасын, тәуекелін және интеграциялық тексеріс қажеттігін көрсету.",
            "Интерфейс, сервер, дерекқор, аутентификация мен авторизация, REST API және қауіпсіздік компоненттері.",
            "Байланыс сызбасы, тәуекел кестесі және нақты оқу сценарийі құжатталды.",
            "Streamlit, FastAPI, SQLModel, SQLite, Docker, TestClient.")
    code(document, "docker compose config\ndocker compose ps\n" + functions("app/database/models.py", "now"))
    archive_graph(document, "architecture.png", "Сәулет және тексеру шекаралары", "Сызба браузерден дерекқорға дейінгі жұмыс ағынын және қауіпсіздік, Docker және сапа тексерісі компоненттерін көрсетеді.")
    table(document, ["Компонент", "Кемінде екі ықтимал ақау", "Қажетті интеграциялық тексеріс"], [
        ("Пайдаланушы интерфейсі", "Мобильдік бетте батырма көрінбейді. Жаңа баға экранда жаңармайды.", "Браузер → Streamlit. Мобильдік көрініс пен бағаны жіберу ағыны."),
        ("Серверлік бөлік", "Критерий ұпайы дұрыс қосылмайды. Сақталған нәтиже API жауабында ескіріп қалады.", "FastAPI → SQLModel. Бағалау және берілген жауапты қайта оқу."),
        ("Дерекқор", "Сыртқы кілт бұзылады. Сәтсіз транзакцияның бөлігі қалып қояды.", "SQLModel → SQLite. Жазба байланысы, шектеу және rollback."),
        ("Аутентификация және авторизация", "Токен мерзімі тексерілмейді. Студент әкімші маршрутына өтеді.", "Токен → рөл → маршрут. 401, 403 және рұқсат етілген ағын."),
        ("REST API", "HTTP күйі келісімнен ауытқиды. Сұрау не жауап денесі схемаға сай келмейді.", "Requests → FastAPI. Әдіс, күй, JSON денесі және сақталу әсері."),
        ("Қауіпсіздік компоненттері", "Жарамсыз файл сигнатурасы қабылданады. Қате жауабы токенді көрсетеді.", "Жүктеу, журнал және қате жауабы. Файл иесі, формат және құпия дерек."),
    ])
    screenshot(document, "09-testing-center.png", "Testing Control Center архитектурасы", "Әкімші жүйе компоненттері мен нақты тексеру артефактілеріне осы бөлімнен өтеді.")
    paragraphs(document, "Талдау және қорытынды. Тек сызбамен ақауды табу мүмкін емес. Мысалы, сервер жазған бағасының студент журналында көрінуі HTTP, авторизация, дерекқор және интерфейс тізбегінің бірлескен жұмысын дәлелдейді.")
    api_section(document)
    db_section(document)
    load_section(document)
    security_section(document)
    automated_section(document)
    ci_section(document)
    document.add_heading("Бақылау сұрақтары", 1)
    for index, (question, answer) in enumerate(QUESTIONS, 1):
        document.add_heading(f"{index}. {question}", 2)
        paragraphs(document, answer)
    document.add_heading("Талаптардың орындалуын тексеру", 1)
    table(document, ["Талап", "Дәлел және күй"], [
        ("Алты архитектуралық компонент, ақаулар және интеграция", "1-бөлім. Сызба және алты жолдық тәуекел кестесі."),
        ("REST әдістері, HTTP кодтары және JSON", "2-бөлім. Сақталған нақты сұраулар мен жауаптар."),
        ("SQLite операциялары және NOT NULL откаты", "3-бөлім. Операциялар мен салыстырылған күйлер."),
        ("Төрт жүктеме сценарийі, бес график және қайта тексеріс", "4-бөлім. Сақталған Locust өлшемдері. Төрт талдау тармағы берілген."),
        ("Бес міндетті қауіпсіздік сценарийі және Bandit", "5-бөлім. Жергілікті HTTP кестесі және статикалық есеп."),
        ("pytest, coverage және код", "6-бөлім. Бастапқы тексеріс нәтижесі және бастапқы файлдар."),
        ("Толық GitHub Actions workflow", "7-бөлім. Конфигурация және кезең сипаттамасы. Қашықтағы орындалу күйі сол бөлімде берілген."),
        ("Оқытушы берген 12 бақылау сұрағы", "Сұрақтардың берілген мәтіні және StudySubmit мысалдары негізіндегі жауаптар."),
    ])
    document.add_heading("Қорытынды", 1)
    paragraphs(document,
        "Интеграциялық тексерістер HTTP келісімін, дерекқор транзакциясын және рөлдік шекараны байланыстырады. SQLite сынағы шектеу бұзылғанда сессияның кері қайтарылғанын көрсетті. Баға критерийлері мен студент журналын тексеру интерфейс пен сервер арасындағы маңызды оқу ағынын қамтиды.",
        "Сақталған Locust өлшемдері 50 пайдаланушыдан бастапқы 100 пайдаланушыға өткенде туындаған ақауды көруге және QueuePool түзетуін кейінгі қайта іске қосылыммен салыстыруға мүмкіндік берді. Қорытынды функционалдық нәтижелер мен тарихи жүктеме деректері бөлек сақталады.",
        "Қорғауда браузерлік көрініс, Docker қызметтерінің жергілікті күйі, pytest, coverage, Bandit, HTTP және SQLite есептері бірге көрсетіледі. GitHub Actions қашықтағы күйі нақты орындалу дерегі пайда болғанда жаңартылады.")
    document.save(PROJECT / "docs/Lab_08_Report.docx")


if __name__ == "__main__":
    lab7()
    lab8()
