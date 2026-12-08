# Лабораториялар бойынша сәйкестік матрицасы

| № | Талап | Жобадағы файл/функция | Тексеру |
|---|---|---|---|
| 1 | ER-диаграмма | `reports/graphs/er.svg`, `er.png` | README ішіне диаграмма енгізілген |
| 1 | Архитектура схемасы | `reports/graphs/architecture.svg` | README ішіне схема енгізілген |
| 1 | Git және Python venv | `.git`, `.gitignore`, `scripts/windows_local.ps1` | Windows launcher venv жасайды |
| 2 | SQLModel ORM, PK/FK | `app/database/models.py` | `tests/test_database.py` |
| 2 | SQLite engine/session | `app/database/db.py` | `test_connect_and_read` |
| 2 | Seed data | `scripts/seed.py` | `tests/conftest.py` baseline fixture |
| 3 | FastAPI + Uvicorn | `app/main.py` | `/health`, `/docs` |
| 3 | Depends DB session | `app/security/access.py` | API TestClient tests |
| 3 | GET/POST | `app/routers/items.py`, `assignments.py` | `tests/test_api.py` |
| 4 | PUT/PATCH | `/items/{id}`, `/assignments/{id}` | PATCH partial update tests |
| 4 | DELETE + 404 | `/items/{id}`, `/assignments/{id}` | CRUD tests |
| 4 | Query filters | `GET /items?search=...&subject_id=...` | `test_assignment_search_filter` |
| 5 | Streamlit frontend | `app/frontend/ui.py` | Browser screenshots in `reports/screenshots/` |
| 5 | Requests API integration | `api()` in `ui.py` | API health / manual UI flow |
| 5 | Search and forms | student/teacher/admin UI pages | Browser/manual test required |
| 6 | Backend Dockerfile | `Dockerfile` | GitHub Actions Compose job |
| 6 | Frontend Dockerfile | `Dockerfile.frontend` | GitHub Actions Compose job |
| 6 | Compose network/volumes | `docker-compose.yml` | GitHub Actions Compose job |
| 7 | pytest TestClient | `tests/` | Сақталған JUnit артефактісі 41 тестті көрсетеді; ағымдағы Windows ортада pytest орындалмады |
| 7 | Code audit | `docs/AI_Code_Audit_KZ.md`, Bandit | `RUN_TESTS_WINDOWS.bat` |
| 7 | README and repository | `README.md`, `.gitignore`, `.github/` | Check remote before pushing |
| 8 | Architecture analysis | `reports/lab8/architecture.md` | Review the component/error matrix |
| 8 | API integration | `scripts/final_checks.py` | `RUN_LAB8_WINDOWS.bat` |
| 8 | DB CRUD and transaction rollback | `scripts/final_checks.py`, `scripts/integration.py` | JSON report |
| 8 | Load: 5/20/50/100 users | `scripts/load.py`, `load_tests/locustfile.py` | Must be run on Windows machine |
| 8 | Security scenarios | `scripts/final_checks.py`, `tests/test_security.py` | HTTP codes and response redaction |
| 8 | CI/CD | `.github/workflows/test.yml` | GitHub Actions must run after push |

## Нақты тексеру нәтижесі осы жаңартуда

- 2026-12-08 күні `compileall`, SQLite схемасы, профиль маршруттары және seed деректерінің қайталанбауы тексерілді. Нәтиже `reports/final/desktop-update-checks.json` файлында сақталған.
- `reports/lab8/junit.xml` сақталған тарихи JUnit артефактісінде 41 тест, 41 сәтті нәтиже, 0 сәтсіздік, 0 қате және 0 өткізіп жіберілген тест бар. Бұл жаңа Windows орындауы емес.
- `reports/lab8/coverage.xml` жеке артефактісі 488/521 жолды, яғни 93,67% қамтуды көрсетеді және XML timestamp-ы 2026-12-04. JUnit файлы одан бөлек жасалғандықтан, екі файлды бір тест іске қосылымының дәлелі ретінде біріктірмейміз.
- `reports/final/api.json`, `database.json` және `security.json` файлдары уақытша SQLite және жергілікті API арқылы тиісінше 9/9, 7/7 және 12/12 сценарийді сақтайды. Бұл өлшемдер Windows-та орындалғанын білдірмейді.
- Жергілікті Windows ортасында pytest және httpx жоқ болғандықтан ағымдағы pytest жинағы орындалмады (`pytest_current: false`). `reports/final` ішінде жаңа JUnit/coverage жұбы жоқ.
- Сақталған Locust өлшемдері `reports/lab8/load/summary.json` файлында тұр. 100 пайдаланушының бастапқы кезеңінде 698 сұраудың 182-сі қате болды; кейінгі қайта өлшем 7 967 сұрауда қате тіркемеді. Бұл жергілікті тарихи нәтижелер, ағымдағы Windows қайта сынағы емес.
- Bandit пен GitHub Actions нәтижесі тек тиісті бастапқы есепте немесе қашықтағы іске қосылымда болғанда расталады; жаңа Windows сканы және осы есепке байланған GitHub Actions run бұл жаңартуда алынбады.
