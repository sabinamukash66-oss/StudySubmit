"""Build the two university reports from generated evidence."""
import ast
import json
import subprocess
import re
import sqlite3
from datetime import datetime, timezone
from textwrap import wrap
from pathlib import Path

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from lxml import etree
from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT / "reports"
UNIVERSITY = "Астана Халықаралық Университеті"
DEPARTMENT = "Ақпараттық технологиялар"
AUTHOR = "Мұқаш Сабина"
GROUP = "ИС 24А-2"
INSTRUCTOR = "Мусайф Маржан"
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
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    section.different_first_page_header_footer = True
    section.header.paragraphs[0].text = f"StudySubmit. №{number} зертханалық жұмыс"
    section.header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in section.header.paragraphs[0].runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
    document.core_properties.author = AUTHOR
    document.core_properties.title = f"№{number} зертханалық жұмыс. StudySubmit"
    for style in document.styles:
        if style.type in (1, 2):
            style.font.name = "Times New Roman"
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.font.bold = False
        if style.type == 1:
            style.paragraph_format.line_spacing = 1.5
    normal = document.styles["Normal"]
    normal.font.size = Pt(14)
    normal.font.name = "Times New Roman"
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    document.styles["Heading 1"].font.size = Pt(15)
    document.styles["Heading 2"].font.size = Pt(13)
    for name in ("Heading 1", "Heading 2", "Heading 3"):
        style = document.styles[name]
        style.font.bold = True
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    document.styles["Title"].font.size = Pt(19)
    document.styles["Title"].font.bold = True
    for name in ("TOC 1", "TOC 2", "TOC 3", "Caption"):
        if name in document.styles:
            document.styles[name].font.bold = False
            document.styles[name].font.name = "Times New Roman"
            document.styles[name].paragraph_format.line_spacing = 1.5
    document.styles["Caption"].font.size = Pt(12)
    for border in document.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.paragraph_format.first_line_indent = Cm(0)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    settings = document.settings._element
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    settings.append(update_fields)
    para = document.add_paragraph(f"{UNIVERSITY}\n{DEPARTMENT}")
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title = document.add_paragraph(f"№{number} зертханалық жұмыс", style="Title")
    title.paragraph_format.space_before = Pt(110)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text in (theme, "StudySubmit", "Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы пәні"):
        document.add_paragraph(text).alignment = WD_ALIGN_PARAGRAPH.CENTER
    para = document.add_paragraph(
        f"Орындаған {AUTHOR}\n"
        f"Тобы {GROUP}\n"
        f"Тексерген {INSTRUCTOR}"
    )
    para.paragraph_format.space_before = Pt(70)
    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    year = document.add_paragraph("2026 жыл")
    year.paragraph_format.space_before = Pt(105)
    year.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_page_break()
    return document


def table_of_contents(document):
    document.add_paragraph("Мазмұны", style="Title")
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    run = OxmlElement("w:r")
    run.append(begin)
    paragraph._p.append(run)
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = ' TOC \\o "1-2" \\h \\z \\u '
    run = OxmlElement("w:r")
    run.append(instruction)
    paragraph._p.append(run)
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    run = OxmlElement("w:r")
    run.append(separate)
    paragraph._p.append(run)
    result = OxmlElement("w:t")
    result.text = "Мазмұн мен бет нөмірлері Word-та өрістер жаңартылғанда автоматты жасалады."
    run = OxmlElement("w:r")
    run.append(result)
    paragraph._p.append(run)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run = OxmlElement("w:r")
    run.append(end)
    paragraph._p.append(run)
    document.add_page_break()


def introduction(document):
    document.add_heading("Кіріспе", 1)
    paragraphs(document,
        "Қазіргі ақпараттық жүйе пайдаланушы интерфейсі, серверлік қызмет, дерекқор және қауіпсіздік тетіктері өзара келісіп жұмыс істегенде ғана сенімді нәтиже береді. Жеке модульдің сынақтан өтуі толық жүйенің тұрақтылығын дәлелдемейді. Сондықтан осы зертханалық жұмыста StudySubmit оқу платформасының компоненттері нақты HTTP сұраулары, SQLite транзакциялары, рөлдік сценарийлер және жүктеме өлшемдері арқылы қарастырылады.",
        "Зерттеу нысаны — университет тапсырмаларын таратуға, студент жұмысын қабылдауға және бағалауға арналған StudySubmit ақпараттық жүйесі. Зерттеу пәні — жүйе компоненттерінің интеграциялық байланысы, деректер тұтастығы, жүктеме кезіндегі мінез-құлқы, қауіпсіздік шекаралары және сапаны автоматты бақылау тәсілдері.",
        "Жұмыстың мақсаты — ақпараттық жүйенің өзара байланысқан компоненттерін кешенді тексеру, ақауларды өлшенген нәтиже арқылы анықтау және оларды түзетудің дәлелді жолдарын көрсету. Осы мақсат үшін архитектура талданды; API және дерекқор операциялары салыстырылды; 5, 20, 50 және 100 виртуалды пайдаланушыға арналған сценарийлер орындалды; қауіпсіздік пен автоматты тексеріс нәтижелері жинақталды; CI/CD үдерісі сипатталды.",
        "Қолданылған әдістерге функционалдық және интеграциялық сынақ, жүктемені сатылы арттыру, HTTP нәтижесін тексеру, транзакцияны кері қайтару, статикалық код талдауы және нәтижелерді салыстыру жатады. Есепте нақты уақыттағы өзгерістер, сақталған бұрынғы сынақ нәтижелері және орындалмаған тексерістер бөлек белгіленеді.",
        "Практикалық маңызы — платформадағы рөлдер мен оқу деректерін қауіпсіз басқаруға, өнімділік шегін анықтауға және келесі әзірлеу қадамдарын басымдықпен жоспарлауға арналған дәлелді негіз беру. Есеп құрылымы кіріспеден, мақсат пен теориядан, архитектурадан, құралдардан, интеграциялық, дерекқорлық, жүктемелік және қауіпсіздік сынақтарынан, CI/CD нәтижелерінен, анықталған ақауларды талдаудан және қорытындыдан тұрады.")


def tools_section(document):
    document.add_heading("Қолданылған бағдарламалық құралдар", 1)
    paragraphs(document,
        "Сынақ ортасы әр құралдың міндетін нақты шекарамен бөледі. HTTP сценарийлері API келісімін, SQL құралдары деректердің сақталуы мен транзакцияны, ал Locust жүйенің бір мезеттегі жүктемеге жауабын өлшейді. Кестедегі соңғы баған әр қорытындыны тексеруге болатын файлмен байланыстырады.")
    table(document, ["Құрал", "Зерттеудегі қызметі", "Нәтиже көзі"], [
        ("Python және Streamlit", "Интерфейсті орындау және жергілікті сценарийлер", "app/frontend/ui.py, compileall нәтижесі"),
        ("FastAPI және Requests", "HTTP API, рөлдік рұқсат және интеграциялық сұраулар", "reports/final/api.json"),
        ("SQLModel және SQLite", "Модельдер, оқу-жазу операциялары және транзакция тұтастығы", "reports/final/database.json"),
        ("pytest және coverage", "Автоматты сынақтар мен код қамтуын есептеу", "reports/lab8/junit.xml, coverage.xml"),
        ("Locust және psutil", "Пайдаланушы жүктемесі, CPU және жад өлшемі", "reports/lab8/load/summary.json"),
        ("Bandit және GitHub Actions", "Статикалық қауіпсіздік талдауы және CI үдерісі", "reports/final/security.json, workflow файлы"),
    ])


def errors_and_fixes(document):
    document.add_heading("Анықталған мәселелер және түзету жолдары", 1)
    paragraphs(document,
        "Төмендегі кесте өлшенген ақауды, оны растайтын бастапқы деректі және орындалған не жоспарланған түзетуді бөледі. Тарихи жүктеме қатесі мен қазіргі Windows ортасында орындалмаған pytest жеке шектеулер ретінде көрсетіледі.")
    table(document, ["Мәселе", "Дәлел", "Түзету немесе келесі қадам"], [
        ("Жүктеме артқанда дерекқор байланысын күту", "100 пайдаланушыда 182 қате, 26,07% және P95 36 000 мс; қайта сынақта 7 967 сұрау сәтті, қате 0, P95 3 200 мс.", "Парольді тексеру кезінде дерекқор сессиясын ертерек босату және байланыс пулын баптау. Нәтиже тек 180 секундтық жергілікті өлшемге қатысты."),
        ("Рөлдік бөлім навигациясы бүйір мәзірде орналасқан", "Алдыңғы көріністе оқу және әкімшілік бөлімдер сол жақ мәзір арқылы ашылатын.", "Студент, оқытушы және әкімшіге арналған бөлім батырмаларын жоғарғы басқару жолағына шығару; хабарландырулар мен кіру тарихын оң жақ панельде көрсету."),
        ("Студент пен оқытушы профиліндегі академиялық мәлімет жеткіліксіз", "Бұрынғы User кестесінде аты-жөні, email, рөл және студентке арналған топ қана болды.", "Тіркеу коды, телефон, факультет, мамандық/пән бағыты, курс, лауазым, ғылыми дәреже және кабинет өрістерін енгізу; ескі SQLite базасына бағандарды деректі өшірмей қосу."),
        ("Қазіргі Windows ортасында толық pytest нәтижесі алынбады", "Виртуалды ортада pytest модулі орнатылмаған.", "Бұл күй есепте орындалмаған деп көрсетілді; бұрын сақталған тест артефактілері тарихи нәтиже ретінде бөлек қаралды. Толық тест үшін RUN_TESTS_WINDOWS.bat қолдану қажет."),
    ])


def paragraphs(document, *values):
    for value in values:
        document.add_paragraph(value)


def code(document, value):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.keep_together = len(value.splitlines()) < 14
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.line_spacing = 1.5
    run = paragraph.add_run(value)
    run.font.name = "Courier New"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string("353E73")


def table(document, headers, rows, title=None):
    grid = document.add_table(rows=1, cols=len(headers))
    grid.style = "Table Grid"
    marker = OxmlElement("w:tblHeader")
    grid.rows[0]._tr.get_or_add_trPr().append(marker)
    for cell, label in zip(grid.rows[0].cells, headers):
        cell.text = str(label)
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
                paragraph.paragraph_format.first_line_indent = Cm(0)
                paragraph.paragraph_format.line_spacing = 1.5
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in paragraph.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(11)
                    run.bold = False
    if title is None:
        title = {
            "Құрал": "Қолданылған бағдарламалық құралдар",
            "Мәселе": "Анықталған мәселелер және түзету жолдары",
            "Тексеру кезеңі": "Автоматтандырылған сынақ нәтижелері",
            "Көрсеткіш": "Автоматты сынақ пен код қамту көрсеткіштері",
            "Өріс": "Іздеу, сүзу және сұрыптау мүмкіндіктері",
            "Дерекқор көрсеткіші": "Оқу дерекқорындағы пайдаланушылар саны",
            "Аты-жөні": "Пайдаланушы профильдеріндегі мәліметтер",
            "Практикалық тапсырма": "Негізгі пән бойынша оқу тапсырмалары",
            "Тексеру": "Қолданба жаңартуын тексеру нәтижелері",
            "Коммит": "Жоба тарихындағы негізгі өзгерістер",
            "Файл немесе бума": "Жобаның негізгі файлдары мен міндеттері",
            "Ақау немесе тәуекел": "Қауіпсіздік тәуекелдері және тексерулер",
            "Пәрмен": "API интеграциялық сынақтарының нәтижелері",
            "Операция": "SQLite CRUD және транзакция нәтижелері",
            "Адам": "Виртуалды пайдаланушылар саны бойынша жүктеме нәтижелері",
            "Пайдаланушы": "Жүктеме кезінде өлшенген жүйе ресурстары",
            "100 пайдаланушы": "Жүз пайдаланушыдағы жүктемені қайта өлшеу",
            "Сценарий санаты": "Автоматтандыру сынақтарының санаттары",
            "Кезең": "CI/CD үдерісінің кезеңдері",
            "Компонент": "Архитектура компоненттері және интеграциялық сынақтар",
            "Сценарий": "StudySubmit жүйесіндегі сынақ сценарийлері",
            "Қабат": "Бағдарламалық қамту қабаттарының сипаттамасы",
            "Талап": "Зертханалық жұмыстың талаптарына сәйкестік",
        }.get(headers[0], "Зерттеу нәтижелері")
    number = getattr(table, "number", 0) + 1
    table.number = number
    caption = document.add_paragraph(f"{number}-кесте. {title}", style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    caption.paragraph_format.first_line_indent = Cm(0)
    caption.paragraph_format.space_before = Pt(3)
    caption.paragraph_format.space_after = Pt(8)
    for run in caption.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.bold = False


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
    image.paragraph_format.first_line_indent = Cm(0)
    image.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption = document.add_paragraph(f"{number}-сурет. {title}", style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.keep_with_next = True
    caption.paragraph_format.first_line_indent = Cm(0)
    caption.paragraph_format.line_spacing = 1.5
    note = document.add_paragraph(explanation)
    note.paragraph_format.first_line_indent = Cm(0)
    note.paragraph_format.line_spacing = 1.5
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
    stage = "Сақталған қорытынды артефакт"
    if not junit.is_file():
        junit = ROOT / "lab8/junit.xml"
        stage = "Бұрын сақталған JUnit артефакті"
        if not junit.is_file():
            return None
    if not coverage.is_file():
        coverage = ROOT / "lab8/coverage.xml"
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    root = etree.parse(junit, parser).getroot()
    cases = root.findall(".//testcase")
    failed = len(root.findall(".//failure")) + len(root.findall(".//error"))
    skipped = len(root.findall(".//skipped"))
    junit_date = datetime.fromtimestamp(junit.stat().st_mtime).strftime("%d.%m.%Y")
    coverage_result = None
    if coverage.is_file():
        coverage_root = etree.parse(coverage, parser).getroot()
        attributes = coverage_root.attrib
        coverage_stamp = attributes.get("timestamp")
        coverage_date = (datetime.fromtimestamp(int(coverage_stamp) / 1000, timezone.utc)
                         .strftime("%d.%m.%Y") if coverage_stamp else "күні көрсетілмеген")
        covered_lines = attributes.get("lines-covered", "—")
        valid_lines = attributes.get("lines-valid", "—")
        coverage_result = (f"{float(attributes['line-rate']):.1%} ({covered_lines}/{valid_lines} жол)", coverage_date)
    return {
        "stage": stage,
        "tests": len(cases),
        "passed": len(cases) - failed - skipped,
        "failed": failed,
        "skipped": skipped,
        "duration": sum(float(case.get("time", 0)) for case in cases),
        "junit_date": junit_date,
        "coverage": coverage_result,
    }


def numbers_table(document):
    numbers = testing_numbers()
    if numbers is None:
        document.add_paragraph("JUnit бастапқы артефактісі қолжетімсіз болды.")
        return
    rows = [
        ("pytest/JUnit", f"{numbers['passed']}/{numbers['tests']} сәтті; {numbers['failed']} сәтсіз; {numbers['skipped']} өткізіліп жіберілді",
         numbers["stage"], numbers["junit_date"]),
    ]
    if numbers["coverage"]:
        rows.append(("Код қамтуы", numbers["coverage"][0], "Жеке coverage артефакті", numbers["coverage"][1]))
    rows.append(("Орындау уақыты", f"{numbers['duration']:.2f} с", "JUnit test case уақытының қосындысы", numbers["junit_date"]))
    table(document, ["Көрсеткіш", "Нәтиже", "Дереккөз", "Күні"], rows,
          title="JUnit және coverage көрсеткіштері; артефакт күндері бөлек көрсетілді")


def research(document):
    document.add_heading("Жоба сипаттамасы және пәндік аймақ", 1)
    paragraphs(document,
        "StudySubmit — университет тапсырмаларын таратуға, жұмыс файлдарын қабылдауға және бағаларды тіркеуге арналған оқу жүйесі. Студент өз оқу тобына тиесілі тапсырманы көреді, файл жүктейді, бағасы мен оқытушы пікірін қарайды. Оқытушы пән және топ бойынша тапсырма жариялап, жіберілген файлды тексереді, бағалау критерийлерін қолданады немесе жұмысты толықтыруға қайтарады. Әкімші пайдаланушыларды, академиялық топтар мен пәндерді басқарады және жүйе мен сынақ нәтижелерін қарайды.",
        "Жүйенің клиенттік бөлігі Streamlit-пен құрастырылған, ал Python сервері FastAPI арқылы HTTP сұрауларын өңдейді. SQLModel деректер моделін SQLite кестелерімен байланыстырады. Аутентификация рөлдік рұқсатпен бірге қолданылады; әр рөлге сәйкес оқу деректері шектеледі. Docker Compose backend және frontend қызметтерін бөлек іске қосып, жергілікті деректер қорын сақтайды [1–3].")


def methodology_section(document):
    document.add_heading("Зерттеу әдістері", 1)
    paragraphs(document,
        "Алдымен архитектура мен рөлдік деректер ағыны талданды. Одан кейін API үшін күтілген және нақты HTTP кодтары, жауап денесі және дерекқорға әсері салыстырылды. SQLite сынағында CRUD операциялары мен NOT NULL шектеуінен кейінгі ROLLBACK тексерілді. Жүктеме 5, 20, 50 және 100 виртуалды пайдаланушы деңгейінде кезең-кезеңімен өлшенді; әр деңгейде сұрау саны, қате үлесі, орташа уақыт, P50, P95, өткізу қабілеті, CPU және RAM жазылды. Қауіпсіздік бөлімінде тіркелу, аутентификация, рөл шекарасы, файл және қате жауабы қаралды. Нәтижелер API, дерекқор, JUnit, coverage және Locust бастапқы файлдарымен салыстырылды [4–9].")


def references_section(document):
    document.add_heading("Пайдаланылған әдебиеттер", 1)
    references = [
        "[1] Streamlit. Understanding Streamlit's client-server architecture. https://docs.streamlit.io/develop/concepts/architecture/architecture (қаралған күні: 08.12.2026).",
        "[2] SQLModel. FastAPI and Pydantic. https://sqlmodel.tiangolo.com/tutorial/fastapi/ (қаралған күні: 08.12.2026).",
        "[3] SQLAlchemy. Session Basics, SQLAlchemy 2.0 Documentation. https://docs.sqlalchemy.org/en/20/orm/session_basics.html (қаралған күні: 08.12.2026).",
        "[4] SQLite. Transaction. https://www.sqlite.org/lang_transaction.html (қаралған күні: 08.12.2026).",
        "[5] FastAPI. Testing. https://fastapi.tiangolo.com/tutorial/testing/ (қаралған күні: 08.12.2026).",
        "[6] pytest. Documentation. https://docs.pytest.org/en/stable/ (қаралған күні: 08.12.2026).",
        "[7] Locust. Configuration and statistics. https://docs.locust.io/en/stable/configuration.html (қаралған күні: 08.12.2026).",
        "[8] OWASP Foundation. Web Security Testing Guide. https://wstg.owasp.org/latest/02-Introduction/ (қаралған күні: 08.12.2026).",
        "[9] GitHub. Workflow syntax for GitHub Actions. https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions (қаралған күні: 08.12.2026).",
        "[10] StudySubmit жобасының бастапқы коды, README, зертханалық талаптар матрицасы және reports бумасындағы бастапқы сынақ артефактілері. Жоба ішіндегі материалдар, 2026.",
    ]
    for reference in references:
        paragraph = document.add_paragraph(reference)
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.left_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT


def current_demo_data():
    path = PROJECT / "data/studysubmit.sqlite"
    if not path.is_file():
        return [], [], {}, []
    uri = f"file:{path.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=5) as connection:
        roles = dict(connection.execute("SELECT role, COUNT(*) FROM user GROUP BY role"))
        groups = connection.execute(
            'SELECT g.name, COUNT(u.id) FROM "group" g '
            'LEFT JOIN user u ON u.group_id=g.id AND u.role=\'student\' '
            'GROUP BY g.id, g.name ORDER BY g.name'
        ).fetchall()
        demos = connection.execute(
            "SELECT role, COUNT(*) FROM user WHERE email LIKE '%.demo%@study.local' GROUP BY role"
        ).fetchall()
        profiles = connection.execute(
            'SELECT u.name,u.role,u.institutional_id,u.faculty,u.specialty,u.study_year,u.position,'
            'u.academic_degree,u.office,g.name FROM user u LEFT JOIN "group" g ON g.id=u.group_id '
            "WHERE u.email LIKE '%@study.local' AND u.role IN ('student','teacher') ORDER BY u.role,u.name"
        ).fetchall()
    return groups, demos, roles, profiles


def current_course_data():
    path = PROJECT / "data/studysubmit.sqlite"
    if not path.is_file():
        return "Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы", []
    course_name = "Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы"
    uri = f"file:{path.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=5) as connection:
        rows = connection.execute(
            'SELECT a.title,g.name,u.name,a.deadline FROM assignment a '
            'JOIN subject s ON s.id=a.subject_id JOIN "group" g ON g.id=a.group_id '
            'JOIN user u ON u.id=a.teacher_id WHERE s.name=? ORDER BY g.name,a.title',
            (course_name,),
        ).fetchall()
    return course_name, rows


def draw_student_group_chart(rows):
    if not rows:
        return None
    output = ROOT / "graphs/admin-students-by-group.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1250, 570), "white")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 35)
    label_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 26)
    small_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 21)
    draw.text((70, 35), "Студенттер саны · оқу топтары бойынша", font=title_font, fill="#243B5A")
    values = [int(row[1]) for row in rows]
    maximum = max(values, default=1) or 1
    left, right, top, bottom = 340, 1120, 125, 495
    line_y = bottom
    draw.line((left, top, left, bottom, right, bottom), fill="#B9C4D3", width=3)
    for index, (name, count) in enumerate(rows):
        y = top + 32 + index * 105
        width = int((right - left - 125) * count / maximum)
        draw.text((70, y + 4), str(name), font=label_font, fill="#344054")
        draw.rounded_rectangle((left, y, left + max(8, width), y + 52), radius=13, fill="#6450F5")
        draw.text((left + max(8, width) + 16, y + 7), str(count), font=label_font, fill="#243B5A")
    draw.text((left, bottom + 24), "Дереккөз: data/studysubmit.sqlite", font=small_font, fill="#667085")
    image.save(output)
    return output


def admin_interface_section(document):
    document.add_heading("Әкімшілік интерфейс пен деректерді реттеу", 1)
    paragraphs(document,
        "Теориялық негіз. Әкімшілік каталогтағы жазбаларды табу үшін іздеу, бір немесе бірнеше шартты қысқарту үшін сүзгі, ал салыстыруға ыңғайлау үшін сұрыптау қолданылады. Жалпы жиын мен сүзгіден кейінгі санды бөлек көрсету сүзгінің әсерін түсіндіреді. Көрсетілген көрсеткіштер дерекқордағы жазбалардан есептелуі қажет; бетке тұрақты сан жазып қою дерек ескіргенде қате қорытынды береді.",
        "Іске асырылуы. Streamlit әкімші бетінде барлық пайдаланушыны API арқылы алады. FastAPI `/users` рөлге қарай қолжетімді тізімді қайтарады, ал SQLModel SQLite-ден оқиды. Іздеу ID, аты-жөні, email, тіркеу коды, байланыс дерегі, факультет, мамандық, курс, лауазым, дәреже, кабинет, рөл, топ және тіркелгі күйін қамтиды. Рөл, оқу тобы және белсенділік бөлек сүзгілермен таңдалады; көрсетілген барлық өріс бойынша өсу және кему ретімен сұрыптауға болады.")
    table(document, ["Өріс", "Іздеу", "Сүзгі", "Сұрыптау"], [
        ("ID", "Иә", "—", "Өсу / кему"),
        ("Аты-жөні", "Иә", "—", "Атауы бойынша"),
        ("Электрондық пошта", "Иә", "—", "Әліпби ретімен"),
        ("Тіркеу коды және телефон", "Иә", "—", "Әліпби ретімен"),
        ("Факультет және мамандық", "Иә", "—", "Әліпби ретімен"),
        ("Оқу курсы", "Иә", "—", "Сан бойынша"),
        ("Лауазым, ғылыми дәреже, кабинет", "Иә", "—", "Әліпби ретімен"),
        ("Рөл", "Иә", "Студент / оқытушы / әкімші", "Рөл атауы бойынша"),
        ("Оқу тобы", "Иә", "Топ атауы бойынша", "Топ атауы бойынша"),
        ("Белсенділік күйі", "Иә", "Белсенді / өшірілген", "Өшірілгеннен белсендіге"),
    ])
    paragraphs(document,
        "Кесте іздеу мен сүзудің әртүрлі қызмет атқаратынын көрсетеді: іздеу жазбаның қажетті өрісін табады, ал сүзгі таңдалған топ пен рөлге сәйкес жиынды қысқартады. Сұрыптау нәтижелердің ретін өзгертеді және бастапқы деректерге әсер етпейді.")
    groups, demos, roles, profiles = current_demo_data()
    total = sum(roles.values())
    table(document, ["Дерекқор көрсеткіші", "Нақты саны"], [
        ("Пайдаланушылардың барлығы", total),
        ("Студенттер", roles.get("student", 0)),
        ("Оқытушылар", roles.get("teacher", 0)),
        ("Әкімшілер", roles.get("admin", 0)),
        ("Демонстрациялық студенттер", dict(demos).get("student", 0)),
        ("Демонстрациялық оқытушылар", dict(demos).get("teacher", 0)),
    ])
    paragraphs(document,
        "Санақ жергілікті SQLite дерекқорындағы рөлдерден есептеледі. Демонстрациялық студенттер мен оқытушылар рөлдік жалпы санның ішінде көрсетілген; олар жалпы санға екінші рет қосылмайды.")
    table(document, ["Аты-жөні", "Рөлі және тіркеу коды", "Факультеті / бағыты", "Оқу тобы / қызметі"], [
        (name, f"{'Студент' if role == 'student' else 'Оқытушы'} · {institutional_id or '—'}",
         f"{faculty or '—'} · {specialty or '—'}",
         f"{group_name or 'Топсыз'} · {study_year}-курс" if role == "student" else
         f"{position or '—'} · {degree or '—'} · {office or '—'}")
        for name, role, institutional_id, faculty, specialty, study_year, position, degree, office, group_name in profiles
    ])
    paragraphs(document,
        "Студент профилінде оқу тобы мен курсы, ал оқытушы профилінде лауазымы, ғылыми дәрежесі және кабинеті көрсетіледі. Қосымша академиялық дерек жоқ болса, кестеде ол сызықшамен белгіленеді.")
    course_name, coursework = current_course_data()
    document.add_heading("Негізгі пәннің қолданбалы оқу жұмыстары", 2)
    paragraphs(document,
        f'Оқу кеңістігінің негізгі пәні — «{course_name}». Оның мазмұны ақпараттық жүйеге қойылатын талаптарды талдау, жүйені UML құралдарымен модельдеу, деректер қорын жобалау және бағдарламалық модульді тестілеу кезеңдерін байланыстырады. Бұл практикалар пәннің қолданбалы бағдарламалық жасақтаманы әзірлеу қағидаларына сәйкес студенттің жобалық жұмысын кезең-кезеңімен ұйымдастырады.')
    if coursework:
        table(document, ["Практикалық тапсырма", "Оқу тобы", "Жауапты оқытушы", "Тапсыру мерзімі"], coursework)
    else:
        paragraphs(document, "Пәнге байланыстырылған практикалық тапсырмалар есеп жасалған сәтте жергілікті SQLite дерекқорынан табылмады.")
    paragraphs(document,
        "Демонстрациялық жазбалар жергілікті оқу базасына ғана енгізілді. Екі студент АТ-26 және АТ-27 топтарына бөлініп, топ сүзгісін сынауға жағдай жасайды; екі оқытушы аты-жөні және email бағандарын салыстыруға мүмкіндік береді. Бірдей seed пәрменін қайта орындау екінші көшірме қоспайды.")
    chart = draw_student_group_chart(groups)
    if chart:
        figure(document, chart, "Студенттерді оқу топтары бойынша бөлу",
               "Диаграмма осы есеп жасалған сәтте жергілікті SQLite дерекқорынан тікелей оқылған санды көрсетеді.", width=6.1)
    else:
        paragraphs(document, "Демонстрациялық дерекқор есеп жасалған сәтте қолжетімсіз болды.")


def current_update_results(document):
    document.add_heading("Ағымдағы интерфейс жаңартуын тексеру", 1)
    paragraphs(document,
        "Бұл бөлім ағымдағы дерекқор көшірмесі мен қолданба кодын тексеру кезінде алынған нәтижелерді бөледі. pytest қайта орындалмаған болса, бұрын сақталған JUnit дерегі жаңа Windows сынағы ретінде көрсетілмейді.")
    path = ROOT / "final/desktop-update-checks.json"
    if not path.is_file():
        paragraphs(document, "Осы жаңартуға арналған тексеріс файлы жасалмады.")
        return
    result = json.loads(path.read_text(encoding="utf-8"))
    table(document, ["Тексеру", "Нәтиже", "Түсіндірме"], [
        ("Python синтаксисін тексеру", "СӘТТІ" if result.get("compileall") else "ӨТКЕН ЖОҚ",
         "app, scripts және tests модульдері compileall арқылы тексерілді."),
        ("SQLite схемасын жаңарту", "СӘТТІ" if result.get("sqlite_migration") else "ӨТКЕН ЖОҚ",
         "Қолданыстағы қордағы жаңа профиль бағандары бар-жоғы тексерілді; бастапқы жазбалар сақталды."),
        ("Студент пен оқытушы профильдері", "СӘТТІ" if result.get("profile_data") else "ӨТКЕН ЖОҚ",
         "Оқу және қызметтік мәліметтерінің демонстрациялық жазбаларда сақталуы тексерілді."),
        ("Профильді құру және өзгерту логикасы", "СӘТТІ" if result.get("profile_routes") else "ӨТКЕН ЖОҚ",
         "Әкімшілік маршруттары жаңа өрістерді қабылдап, ORM арқылы SQLite-ге сақтауы тексерілді."),
        ("Рөлге сай бөлімдер навигациясы", "СӘТТІ" if result.get("navigation_top") else "ӨТКЕН ЖОҚ",
         "Студент, оқытушы және әкімші бөлімдеріне өтетін батырмалар жұмыс аймағының жоғарғы жағында орналасқан."),
        ("SQLite демонстрациялық деректері", "СӘТТІ" if result.get("seed_idempotent") else "ӨТКЕН ЖОҚ",
         "Seed қайта орындалғаннан кейін тесттік тіркелгілер саны өзгермеуі керек."),
        ("Жергілікті pytest", "ОРЫНДАЛМАДЫ" if not result.get("pytest_current") else "СӘТТІ",
         result.get("pytest_note", "Нәтиже осы жұмыс ортасынан алынды.")),
    ])
    paragraphs(document,
        f"Дерекқорды тексеру сәтіндегі рөлдік санау: студенттер — {result.get('students', '—')}, оқытушылар — {result.get('teachers', '—')}, әкімшілер — {result.get('admins', '—')}. Бұл — жергілікті демонстрациялық база; нақты пайдаланушы жүктемесі емес.")
    paragraphs(document,
        "Жұмыс бетінде әр рөлдің бөлімдері жоғарғы навигациядан ашылады. Оң жақ панель ағымдағы аккаунттың жаңа хабарламаларын және кіру/шығу тарихын көрсетеді; хабарландырулар панелі 30 секунд сайын жаңартылады. Жаңа тапсырма, студент жұмысы, тексеру, түзетуге қайтару және баға қою оқиғаларына арналған хабарламалар жеке пайдаланушыға бағытталады.")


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
    table.number = 0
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
    ], title="GET және POST сұрауларының функционалдық сценарийлері")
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
    paragraphs(document,
        f"{name} бөлімі жүйенің тиісті бөлігін зертханалық талаппен салыстырады. Төмендегі кестеде тексеру мақсаты, күтілетін шарт, орындалған әрекет және пайдаланылған құралдар берілген.")
    table(document, ["Тармақ", "Сипаттама"], [
        ("Мақсат", goal), ("Талап", requirement), ("Орындалуы", execution), ("Құралдар", tools),
    ], title=f"{name} бөлімінің мақсаты мен орындалуы")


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
    explanations = [
        "Бұл сұрау оқытушы рөлімен тапсырмалар тізімін алып, жауап құрылымы мен қолжетімділік шекарасын тексереді.",
        "Бұл сценарий жарамды тапсырманы жіберіп, оның сақталуын және HTTP 201 жауабын тексереді.",
        "Бұл сұрау тапсырма деректерін жаңартып, HTTP 200 жауабымен бірге өзгертілген мәнді қайта оқиды.",
        "Бұл операция тапсырманы жойып, HTTP 204 жауабының бос денемен берілуін тексереді.",
        "Жойылған жазбаны қайта оқу кезінде HTTP 404 қайтарылып, жоқ объектінің дұрыс өңделуі бағаланады.",
        "Міндетті атауы бос тапсырма жіберіліп, валидатордың HTTP 422 жауабы тексеріледі.",
        "Бос JSON денесі схеманың міндетті өрістерін анықтауын және өріс деңгейіндегі қателерді қайтаруын тексереді.",
        "Синтаксистік қате JSON жіберіліп, HTTP 400 жауабының қауіпсіз пішімі тексеріледі.",
        "Токенсіз сұрау авторизация шекарасын тексеріп, HTTP 401 жауабымен салыстырылады.",
    ]
    for index, row in enumerate(rows, 1):
        document.add_heading(f'{index}. {row["method"]} {row["endpoint"]}', 2)
        paragraphs(document, explanations[index - 1] if index <= len(explanations) else
                   "Сценарийдің мақсаты, нақты сұрау деректері және сервер жауабы төменде көрсетілген.")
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
        ], title="Қауіпсіздік тексерістерінің нақты HTTP нәтижелері")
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
    paragraphs(document, "Төменде есеп дайындалған сәттегі .github/workflows/test.yml файлының толық мазмұны берілген. GitHub Actions workflow файлдары оқиғаларға байланған автоматты жұмыс ағынын сипаттайды [9].")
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
    from scripts.lab8_compact import build_compact
    return build_compact()


if __name__ == "__main__":
    lab7()
    lab8()
