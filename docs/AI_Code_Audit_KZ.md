# AI Code Audit · Codex

## Аудит сұрауы

Пайдаланушының тапсырмасынан: «Найти реальную причину ошибки регистрации. Исправить обнаруженный дефект. Проверить frontend и backend. Показывать конкретную причину ошибки на казахском языке». Кейінгі толықтыру: «Добавь отдельный раздел AI Code Audit с реальными доказательствами проверки кода через Codex: запрос аудита, проверенные файлы, обнаруженные ошибки, код до и после исправления, результаты тестирования и ссылки на коммиты».

Codex тексеруге FastAPI валидациясын, Streamlit формасын, жұмысты тексеру кезіндегі рөл мен иелік шектеулерін, SQLite өзгерістерін және CI іске қосылымын алды. Жүйе нақты қолданушының қандай мән енгізгенін сақтамайды. Сондықтан тіркелу хабарламасының ақауы әлсіз құпиясөз және бос деректер арқылы қайта көрсетілді.

| Тексерілген файлдар | Тексеру бағыты |
| --- | --- |
| `app/main.py`, `app/services/validation.py`, `app/services/schemas.py`, `app/routers/auth.py` | 422 диагностикасы, құпия өрістер, қайталанған email және тіркелу рөлі |
| `app/frontend/ui.py` | Пішіндегі қатенің берілуі, тіркелу және файл жүктеу күйі |
| `app/routers/submissions.py`, `app/routers/learning.py`, `app/database/models.py` | Рөл және иелік тексерісі, критерий шектері, қайта тапсыру, бұрынғы бағаны сақтау |
| `tests/test_assessment.py`, `tests/test_security.py`, `scripts/final_checks.py` | Регрессия, тікелей HTTP тексерісі және сынақ деректері |
| `.github/workflows/test.yml` | Қашықтағы pytest модуль импорты, Docker және есеп артефактілері |

## 1. Тіркелу себебі жоғалды

Бұрын `app/main.py` JSON дұрыс оқылса, барлық 422 жауаптарына бір мәтін берді. `fields` тек өріс жолы мен техникалық кодты алып жүретін.

```python
"detail": "JSON пішімі қате" if invalid_json else "Енгізілген деректерді тексеріңіз",
"fields": [{"path": entry["loc"], "type": entry["type"]} for entry in error.errors()],
```

Түзетілген нұсқада әр қатеге қолданушыға түсінікті мәтін қосылды. Қате жауапта құпиясөздің өзі және Pydantic кіріс мәні жарияланбайды.

```python
fields = [
    {"path": entry["loc"], "type": entry["type"], "message": describe_validation(entry)}
    for entry in error.errors()
]
invalid_json = any(field["type"] == "json_invalid" for field in fields)
detail = "JSON пішімі қате" if invalid_json else fields[0]["message"]
```

Әлсіз құпиясөз үшін браузерде «Құпиясөз кемінде 12 таңбадан тұруы керек» мәтіні көрсетілді. HTTP тексерісі бос құпиясөзге 422, қайталанған email-ге 409, студенттің әкімші маршрутына 403 және жарамсыз JSON-ға 400 алғанын сақтады. [Түзету коммиті](https://github.com/germgne7-cmd/StudySubmit-Premium/commit/5e9d8c65057e879d04c887421e94ed672121dc63)

## 2. Бағалау келісімшартындағы олқылық

Бұрын API жалпы санды ғана сақтайтын. Біркелкі критерийді серверде тексеру және қайтарылған жұмысты бөлек күйде ұстау мүмкіндігі қосылды.

```python
# Бұрын
values = {"score": payload.score, "comment": payload.comment}
```

```python
# Кейін
criteria = payload.criteria.model_dump() if payload.criteria else None
score = payload.criteria.total if payload.criteria else payload.score
values = {"score": score, "comment": payload.comment}
store_review(database, identifier, "graded", payload.comment, instant, criteria)
```

Тест 40/30/20/10 шектерін, дұрыс жиынтықты, тексеру рөлін, қайта жіберу барысын және жаңа кестеден кейінгі бұрынғы бағаны тексереді. [Түзету коммиті](https://github.com/germgne7-cmd/StudySubmit-Premium/commit/5e9d8c65057e879d04c887421e94ed672121dc63)

## 3. Linux CI жоба пакетін импорттай алмады

Алғашқы нақты GitHub Actions іске қосылымында `ModuleNotFoundError: No module named 'app'` тіркелді. Workflow жобаның түбірін импорт жолына қосатын модульдік шақыруға көшті.

```bash
# Бұрын
pytest -v --junitxml=artifacts/junit.xml --cov=app

# Кейін
python -m pytest -v --junitxml=artifacts/junit.xml --cov=app
```

[Алғашқы сәтсіз іске қосылым](https://github.com/germgne7-cmd/StudySubmit-Premium/actions/runs/47420171725) · [CI түзету коммиті](https://github.com/germgne7-cmd/StudySubmit-Premium/commit/eebb7e8)

## Дәлелдер

- [pytest есебі](../reports/final/pytest.txt) · 50 сәтті сынақ, backend қамтуы 95 пайыз.
- [HTTP қауіпсіздік сценарийлері](../reports/final/security.json) · 12 сәтті тексеріс.
- [Bandit JSON](../reports/final/bandit.json) · 0 ескерту. Kazakh өріс атауы туралы B105 сигналы жолдың құпиясөз емес екенін тексергеннен кейін дәл сол ережеге арналған ескертпемен белгіленді.
- [Git өзгерістері](https://github.com/germgne7-cmd/StudySubmit-Premium/compare/3cfcb7f...main) · тексерілген кодтың бастапқы және жаңартылған нұсқалары.
