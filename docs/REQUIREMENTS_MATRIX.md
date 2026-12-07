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
| 7 | pytest TestClient | `tests/` | 55 tests passed in this review environment |
| 7 | Code audit | `docs/AI_Code_Audit_KZ.md`, Bandit | `RUN_TESTS_WINDOWS.bat` |
| 7 | README and repository | `README.md`, `.gitignore`, `.github/` | Check remote before pushing |
| 8 | Architecture analysis | `reports/lab8/architecture.md` | Review the component/error matrix |
| 8 | API integration | `scripts/final_checks.py` | `RUN_LAB8_WINDOWS.bat` |
| 8 | DB CRUD and transaction rollback | `scripts/final_checks.py`, `scripts/integration.py` | JSON report |
| 8 | Load: 5/20/50/100 users | `scripts/load.py`, `load_tests/locustfile.py` | Must be run on Windows machine |
| 8 | Security scenarios | `scripts/final_checks.py`, `tests/test_security.py` | HTTP codes and response redaction |
| 8 | CI/CD | `.github/workflows/test.yml` | GitHub Actions must run after push |

## Нақты тексеру нәтижесі осы жаңартуда

- Python файлдары `compileall` арқылы синтаксистік тексеруден өтті.
- pytest: 57 passed.
- Бұл тексеріс ChatGPT-дің Linux/Python 3.13 ортасында, архив ішіндегі SQLModel 0.0.50 pure-Python пакетін пайдаланып орындалды. Бұл Windows-тағы тәуелділіктерді орнату немесе GitHub Actions-тың сәтті өткенін білдірмейді.
- Locust жүктемелік сценарийлері осы ортада іске қосылған жоқ. Оларды Windows-та `RUN_LAB8_WINDOWS.bat` арқылы іске қосып, нақты нәтижені тіркеу қажет.
- Bandit осы ортада орнатылмағандықтан жаңа скан орындалмады. Windows-та `RUN_TESTS_WINDOWS.bat` толық тәуелділіктермен іске қосады.
