# StudySubmit — студенттердің жұмыстарын қабылдау жүйесі

**Пәні:** Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы  
**Жоба түрі:** Университеттің оқу тапсырмаларын қабылдау және бағалау жүйесі  
**Технологиялар:** Python 3.11–3.13, FastAPI, SQLModel, SQLite, Streamlit, Requests, pytest, Locust, Bandit, Docker Compose.

## 1. Жобаның мақсаты

StudySubmit студенттерге өз тобына берілген тапсырмаларды көруге және орындалған жұмыс файлдарын жіберуге мүмкіндік береді. Оқытушы өз тапсырмалары бойынша жіберілген жұмыстарды қарап, бағалап, кері байланыс береді. Әкімші пайдаланушыларды, оқу топтарын және пәндерді басқарады.

## 2. Жүйе архитектурасы

- **Frontend:** Streamlit интерфейсі (`app/frontend/ui.py`).
- **Backend:** FastAPI REST API (`app/main.py`, `app/routers/`).
- **ORM және деректер қоры:** SQLModel + SQLite (`app/database/`).
- **Аутентификация:** Argon2 хэштері және мерзімі бар Bearer сессия токендері.
- **Рөлдер:** `student`, `teacher`, `admin`.
- **Тестілеу:** pytest, FastAPI TestClient, Locust және Bandit.
- **CI/CD:** GitHub Actions (`.github/workflows/test.yml`).

![Жүйе архитектурасы](reports/graphs/architecture.svg)

![ER диаграммасы](reports/graphs/er.svg)

## 3. Негізгі мүмкіндіктер

### Студент
- тіркелу және жүйеге кіру;
- өз тобына арналған тапсырмаларды көру;
- тапсырманы іздеу және пән бойынша сүзу;
- PDF, Office және ZIP/RAR файлдарын 10 МБ шегінде жіберу;
- жұмыс мәртебесін, бағасын және оқытушы пікірін көру.

### Оқытушы
- тапсырма құру, толық өзгерту (PUT), ішінара өзгерту (PATCH) және жою;
- өз тапсырмаларына жіберілген жұмыстарды көру және файлды жүктеу;
- жұмысты тексеруге алу немесе түзетуге қайтару;
- 0–100 балл немесе критерийлер бойынша баға қою.

### Әкімші
- пайдаланушы тіркелгілерін басқару;
- топтар мен пәндерді басқару;
- аудит журналын көру;
- жүйе статистикасын қарау.

## 4. Жоба құрылымы

```text
StudySubmit_Premium/
├── app/
│   ├── database/       # SQLModel модельдері, engine және сессия
│   ├── routers/        # FastAPI маршруттары
│   ├── security/       # аутентификация және рөлдер
│   ├── services/       # валидация және схемалар
│   └── frontend/       # Streamlit интерфейсі мен компоненттері
├── tests/              # pytest автоматты және интеграциялық тесттері
├── load_tests/         # Locust сценарийлері
├── scripts/            # seed, интеграция, жүктеме және есеп скрипттері
├── reports/            # диаграммалар, тест нәтижелері және скриншоттар
├── docs/               # зертханалық есептер мен нұсқаулықтар
├── Dockerfile
├── Dockerfile.frontend
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 5. Windows жүйесінде іске қосу (Docker міндетті емес)

### Алдын ала орнату
1. Windows 10/11.
2. Python 3.12 (ұсынылады; 3.11 немесе 3.13 та қолданыла алады).
3. Python орнатқанда **Add Python to PATH** және Python Launcher (`py`) параметрлерін қосыңыз.

### Бірінші іске қосу
1. Архивті толық шығарып алыңыз.
2. `StudySubmit_Premium` бумасын ашыңыз.
3. `START_WINDOWS.bat` файлын екі рет басыңыз.
4. Бірінші іске қосуда виртуалды орта `.venv` жасалады және `requirements-runtime.txt` тәуелділіктері орнатылады. Интернет қосулы болуы керек.
5. Демо SQLite базасы `data/studysubmit.sqlite` ішінде жасалады.
6. Екі сервис іске қосылады, браузер автоматты түрде ашылады.

Мекенжайлар:
- Streamlit интерфейсі: <http://localhost:8501>
- FastAPI Swagger UI: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

Қайта іске қосу үшін де `START_WINDOWS.bat` қолданылады. Тоқтату үшін `STOP_WINDOWS.bat` файлын басыңыз. База файлы жойылмайды.

### Оқу демо тіркелгілері

| Рөл | Email |
|---|---|
| Студент | `student@study.local` |
| Оқытушы | `teacher@study.local` |
| Әкімші | `admin@study.local` |

Демо құпиясөзі: `StudyDemo-2026!`

Бұл тіркелгілер тек жергілікті оқу демосына арналған. Нақты жүйеде қолданбаңыз. Демо режимі Windows launcher арқылы ғана қосылады.

### Қолмен іске қосу (егер BAT файлын іске қосқыңыз келмесе)

PowerShell терминалында `StudySubmit_Premium` бумасына өтіп:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-runtime.txt
python -m scripts.seed --db data/studysubmit.sqlite
$env:STUDYSUBMIT_DB = "data/studysubmit.sqlite"
$env:STUDYSUBMIT_DEMO_MODE = "1"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Екінші PowerShell терезесінде:

```powershell
cd "путь\к\StudySubmit_Premium"
.\.venv\Scripts\Activate.ps1
$env:STUDYSUBMIT_API = "http://127.0.0.1:8000"
python -m streamlit run app/frontend/ui.py --server.address 127.0.0.1 --server.port 8501
```

Егер PowerShell venv белсендіруге рұқсат бермесе, `.venv\Scripts\python.exe -m ...` түрінде тікелей іске қосыңыз.

## 6. Тестілеу

Барлық dev/test тәуелділіктерін орнатып, pytest және Bandit тексерістерін орындау үшін:

```text
RUN_TESTS_WINDOWS.bat
```

Қолмен:

```powershell
python -m pip install -r requirements.txt
python -m pytest -v
python -m bandit -r app
```

Тесттер `tests/` бумасында орналасқан. Тесттер оқшауланған уақытша SQLite базасын пайдаланады; жергілікті оқу деректерін өзгертпейді.

## 7. №8 зертханалық жұмыстың интеграциялық және жүктемелік сынақтары

1. Алдымен `START_WINDOWS.bat` арқылы серверді іске қосыңыз.
2. `RUN_LAB8_WINDOWS.bat` файлын іске қосыңыз.
3. Скрипт API/дерекқор/қауіпсіздік тексерістерін жүргізеді.
4. Locust сценарийлері мына ретпен орындалады: 5 пайдаланушы / 1 минут; 20 / 2 минут; 50 / 3 минут; 100 / 3 минут.
5. Нәтижелер `reports/lab8/` және `reports/lab8/load/` бумаларына сақталады.

Жүктемелік тестілеу бірнеше минутқа созылады. Оны орындау кезінде компьютерді өшірмеңіз. Бұл тесті тек өзіңіздің жергілікті оқу серверіңізге орындаңыз.

## 8. Docker арқылы іске қосу (ЛР №6)

Docker Desktop орнатылған жағдайда:
- `START_DOCKER_WINDOWS.bat` — контейнерлерді құрастырып іске қосу;
- `STOP_DOCKER_WINDOWS.bat` — контейнерлерді тоқтату.

Немесе:

```powershell
docker compose -f docker-compose.yml -f compose.demo.yml up --build -d --wait
```

Compose желісінде Streamlit backend-ке `http://backend:8000` мекенжайы арқылы қосылады. SQLite деректері Docker volume ішінде сақталады.

## 9. Git және GitHub

Жоба `.gitignore` және `.dockerignore` файлдарымен жабдықталған. `.venv`, кэш, локалдық SQLite дерекқоры және құпия конфигурациялар репозиторийге жіберілмейді.

Өз GitHub репозиторийіңізге жібермес бұрын `git remote -v` арқылы remote мекенжайын тексеріңіз. Қажет болса, өз репозиторийіңіздің URL мекенжайын орнатыңыз:

```bash
git remote set-url origin https://github.com/USERNAME/REPOSITORY.git
git status
git add .
git commit -m "feat: complete StudySubmit information system"
git push -u origin main
```

## 10. Технология мен зертханалық жұмыстардың сәйкестігі

| Зертхана | Жобадағы іске асырылуы |
|---|---|
| №1 — архитектура, ER, Git, Python орта | `reports/graphs/`, README, `.gitignore`, Git репозиторийі, Windows venv launcher |
| №2 — SQLModel, FK, seed | `app/database/models.py`, `app/database/db.py`, `scripts/seed.py` |
| №3 — FastAPI, GET/POST, Depends, Swagger | `app/main.py`, `app/routers/`, `/docs` |
| №4 — PUT/PATCH/DELETE, query filters | `/items` және `/assignments` маршруттары; `search`, `subject_id` параметрлері |
| №5 — Streamlit, Requests, кесте, формалар | `app/frontend/ui.py`, `app/frontend/components/` |
| №6 — Docker және Compose | `Dockerfile`, `Dockerfile.frontend`, `docker-compose.yml`, `.dockerignore` |
| №7 — pytest, TestClient, CI | `tests/`, `.github/workflows/test.yml` |
| №8 — интеграция, БД транзакциясы, Locust, қауіпсіздік, CI/CD | `scripts/final_checks.py`, `scripts/load.py`, `load_tests/locustfile.py`, `tests/`, Bandit, GitHub Actions |

## 11. Маңызды ескертулер

- Жоба осы нұсқада Python/FastAPI/SQLModel/Streamlit технологияларына бейімделген. Бұрынғы ASP.NET Core MVC жобасы архивтің жоғарғы деңгейінде бөлек сақталады, бірақ зертханалық тапсырмаларды орындау үшін осы Python нұсқасын қолданыңыз.
- Жергілікті Python нұсқасы, тәуелділіктер және нақты Windows компьютеріндегі порттардың бос болуы іске қосуға әсер етуі мүмкін.
- Алдыңғы Mac компьютерінен келген `reports/` ішіндегі нәтижелер — бұрын жасалған есептер. Өз Windows компьютеріңіздегі жаңа нәтижелерді `RUN_TESTS_WINDOWS.bat` және `RUN_LAB8_WINDOWS.bat` арқылы қайта жасаңыз.
- Жүктемелік тест нәтижелері алдын ала ойдан толтырылмайды: олар Locust нақты іске қосылғаннан кейін ғана есепке енгізіледі.
