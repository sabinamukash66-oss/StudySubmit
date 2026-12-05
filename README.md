# StudySubmit Premium

- **Автор** Мұқаш Сабина
- **Топ** ИС-24,А-2
- **Оқу нұсқасы** №5, университеттік LMS

## 1. Пәндік аймақтың сипаттамасы

StudySubmit университеттегі тапсырма тарату, жұмыс қабылдау және бағалау үдерістерін бір ортаға жинайды. Студент өз тобының тапсырмаларын көреді, жұмысын жібереді, бағасын және оқытушы пікірін оқиды. Оқытушы тапсырмалар мен өзіне жіберілген жұмыстарды басқарады. Әкімші тіркелгілерді, рөлдерді, пайдаланушылардың белсенділігін, топтар мен пәндерді басқарады және аудит пен тест есептерін қарайды.

Бастапқы ASP.NET Core MVC жобасы Identity және SQL Server қолданады. Premium нұсқасы оның үш рөлін, топқа тағайындауды, файлдарды авторизациямен жүктеуді, 0–100 бағасын және аудитті Python жүйесіне тасымалдайды. Жаңа SQLite дерекқоры дербес. Бастапқы деректің дампын импорттау қарастырылмаған.

## 2. Деректер архитектурасы және ER диаграммасы

![ER диаграммасы](reports/graphs/er.svg)

Браузер → Streamlit → Requests → FastAPI → SQLModel / SQLAlchemy → SQLite. Файлдың байттары және метадеректері бір SQLite транзакциясында сақталады. Баға жіберілген жұмыспен бір-бір байланыста. Топ, пән және тапсырма сыртқы кілттермен байланысады. Құпиясөз Argon2id көмегімен хэштеледі. Bearer токенінің дайджесті мен аяқталу уақыты сақталады.

- [Бастапқы жобаны талдау](docs/Source_Analysis_KZ.md)
- [Жүйе архитектурасы](reports/graphs/architecture.svg)
- [Компоненттердің тәуекелдері және интеграция нүктелері](reports/lab8/architecture.md)
- [Codex көмегімен орындалған аудит](reports/lab7/audit.md)

## 3. Технологиялық стек

Python 3.12, FastAPI, Uvicorn, SQLModel, SQLAlchemy, SQLite, Streamlit, Requests, HTML, CSS, JavaScript, SVG, Plotly, Matplotlib, pytest, pytest-cov, httpx, FastAPI TestClient, Locust, Bandit, psutil, Docker, Docker Compose, Git және GitHub Actions. Codex кодты әзірлеу, ревью, тесттерді орындау және құжаттаманы дайындау үшін қолданылды.

## 4. Жергілікті орналастыру

Python 3.12 және екі бос порт қажет. Бірінші терминалда:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed --db data/demo.sqlite
STUDYSUBMIT_DB=data/demo.sqlite python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Екінші терминалда:

```bash
source .venv/bin/activate
python -m streamlit run app/frontend/ui.py --server.address 127.0.0.1
```

- Интерфейс — http://localhost:8501
- Swagger — http://localhost:8000/docs
- Денсаулық тексерісі — http://localhost:8000/health

| Рөл | Оқу тіркелгісі |
| --- | --- |
| Студент | `student@study.local` |
| Оқытушы | `teacher@study.local` |
| Әкімші | `admin@study.local` |

Үшеуінің ортақ оқу құпиясөзі — `StudyDemo-2026!`. Бұл оқу деректері жергілікті демонстрацияға арналған. Swagger-де `POST /auth/login` жауабынан алынған `access_token` мәнін Authorize терезесіне енгізіңіз.

### Docker

Docker daemon іске қосулы болуы керек. Порттар бос болған соң:

```bash
docker compose down
docker compose up --build -d --wait
docker compose exec backend python -m scripts.seed --db /srv/data/studysubmit.sqlite
docker compose ps
```

Backend ішкі желіде `backend:8000` арқылы қолжетімді. SQLite деректері `study_data` томында сақталады. Compose порттарын `API_PORT` және `UI_PORT` арқылы өзгертуге болады. Есептерді контейнерге көшіру үшін frontend кескінін қайта жинаңыз.

## 5. Тесттерді іске қосу

```bash
python -m pytest -v
python -m pytest -v --junitxml=reports/lab8/junit.xml --cov=app \
  --cov-report=html:reports/lab8/coverage --cov-report=xml:reports/lab8/coverage.xml
python -m scripts.test_html
python -m scripts.integration
bandit -r app -f json -o reports/lab8/bandit.json
python -m scripts.load
python -m scripts.load_summary
python -m scripts.diagrams
python -m scripts.browser
```

HTTP тексерісі алдын ала іске қосылған жергілікті оқу API серверін қолданады. SQLite тексерісі мен pytest бөлек дерекқорларды қолданады. Locust скрипті 8018 портында өз Uvicorn үдерісін іске қосады және 5, 20, 50, 100 пайдаланушыны тиісінше 1, 2, 3, 3 минут жүргізеді. Браузер сценарийі жергілікті Google Chrome-ды қолданады және демонстрациялық базаға оқу жазбаларын енгізеді.

- [№7 зертханалық есеп](docs/Lab_07_Report.docx)
- [№8 зертханалық есеп](docs/Lab_08_Report.docx)
- [Қорғауға дайындық](docs/Defense_KZ.md)
- [pytest хаттамасы](reports/lab8/pytest.txt)
- [Locust жиынтығы](reports/lab8/load/summary.csv)
- [GitHub Actions конфигурациясы](.github/workflows/test.yml)

GitHub Actions алғашқы рұқсат етілген push немесе pull request кезінде іске қосылады. Репозиторийді GitHub-та жариялау автордың мақұлдауынан кейін орындалады.

Қамту есептері FastAPI backend кодын өлшейді. Streamlit интерфейсі Playwright браузер сценарийімен тексеріледі. Жүктемелік түзетуден кейінгі 100 пайдаланушының деректері `reports/lab8/load/retest` бумасында сақталады.

## Оқытушыға арналған демо іске қосу

- macOS жүйесінде `START_MAC.command`, Windows жүйесінде `START_WINDOWS.bat` файлын ашыңыз.
- `RUN_TESTS_MAC.command` және `RUN_TESTS_WINDOWS.bat` pytest-ті оқшауланған Docker контейнерінде іске қосады.
- `STOP_MAC.command` және `STOP_WINDOWS.bat` контейнерлерді тоқтатады, SQLite томын сақтайды.
- [Оқытушы нұсқаулығы](docs/Instructor_KZ.md)

Демонстрациялық батырмалар тек `compose.demo.yml` арқылы оқу режимінде ашылады. Әдеттегі Compose іске қосылымы оқу есептік жазбаларына арналған жылдам кіруді қоспайды.

## Соңғы тексеріс пен мұрағат

[Соңғы тест хаттамалары](reports/final) және [алдыңғы нәтижелер](reports/lab8) бөлек сақталады. Ұзақ Locust сценарийлері бастапқы өлшем ретінде сақталады. CI жұмыс ағыны тест, қамту, Bandit, Docker жинау, healthcheck және артефактілерді жариялау кезеңдерін қамтиды.

## Интерфейс және жұмыс ағыны

![StudySubmit басты беті](reports/final/screenshots/01-landing-desktop.png)

[Студент кабинеті](reports/final/screenshots/10-student.png) · [Оқытушы кабинеті](reports/final/screenshots/04-teacher.png) · [Әкімші кабинеті](reports/final/screenshots/08-admin.png) · [Бағалар журналы](reports/final/screenshots/13-student-grade-journal.png) · [Тестілеуді басқару орталығы](reports/final/screenshots/09-testing-center.png)

![Жүйе архитектурасы](reports/graphs/architecture.svg)

## Тексеріс нәтижелері

[![StudySubmit CI](https://github.com/germgne7-cmd/StudySubmit-Premium/actions/workflows/test.yml/badge.svg)](https://github.com/germgne7-cmd/StudySubmit-Premium/actions/workflows/test.yml)

| Тексеріс | Нәтиже |
| --- | --- |
| pytest | 50 сәтті сынақ, backend қамтуы 95% |
| HTTP API және SQLite | 9 HTTP және 7 дерекқор тексерісі сәтті |
| Қауіпсіздік | 12 HTTP сценарийі сәтті, Bandit 0 ескерту |
| Соңғы Locust smoke | 5 пайдаланушы, 20 секунд, 65 сұрау, 0 қате |

[Codex аудиті және код айырмалары](docs/AI_Code_Audit_KZ.md) · [pytest HTML](reports/final/tests.html) · [Алдыңғы жүктеме өлшемдері](reports/lab8/load/summary.csv) · [Соңғы қысқа жүктеме өлшемі](reports/final/load-smoke.json)

[Расталған GitHub Actions нәтижесі](https://github.com/germgne7-cmd/StudySubmit-Premium/actions/runs/47544176535) · Linux pytest, Bandit және Docker Compose тексерістері сәтті. Windows runner үш скриптті Docker пәрмендерінің сынақ үлгісімен орындады.

## Басқа компьютерге көшіру

Docker және Git орнатыңыз. Жобаны `git clone https://github.com/germgne7-cmd/StudySubmit-Premium.git` пәрменімен көшіріп, жоба бумасынан операциялық жүйеңізге арналған іске қосу скриптін ашыңыз. Жаңа компьютер бос SQLite томын жасап, оқу деректерін енгізеді. Қолданыстағы деректер қажет болса, бастапқы компьютердегі SQLite томының бөлек сақтық көшірмесін қолданыңыз.
