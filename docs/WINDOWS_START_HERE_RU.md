# StudySubmit — Windows жүйесінде нөлден іске қосу

## 1. Қажетті бағдарламалар
- Windows 10 немесе Windows 11.
- Python 3.12 (ұсынылады; 3.11/3.13 қолдау көрсетіледі).
- Visual Studio Code немесе PyCharm — кодты қарау үшін.
- Git — репозиториймен жұмыс үшін.
- Docker Desktop — тек №6 зертханалық жұмысты орындау үшін. Кәдімгі іске қосуға Docker керек емес.

Python орнатқанда `Add Python to PATH` және Python Launcher (`py`) опцияларын таңдаңыз.

Тексеру:
```powershell
py --version
py -3.12 --version
git --version
```

## 2. Архивті шығару
1. ZIP файлын Windows-тағы қысқа жолға шығарыңыз, мысалы `C:\\StudySubmit`.
2. Ішінен `StudySubmit_Premium` бумасын ашыңыз.
3. Сол бумада `START_WINDOWS.bat` файлы болуы керек.

## 3. Бірінші іске қосу
1. Интернетке қосылыңыз (Python пакеттерін орнату үшін).
2. `START_WINDOWS.bat` файлын екі рет басыңыз.
3. Бірінші рет `.venv` виртуалды ортасы жасалып, қажетті пакеттер орнатылады.
4. Демо базаға тест деректері қосылады.
5. FastAPI және Streamlit іске қосылып, браузер ашылады.

Мекенжайлар:
- `http://localhost:8501` — сайт.
- `http://localhost:8000/docs` — Swagger.
- `http://localhost:8000/health` — сервер мен БД байланысын тексеру.

## 4. Демо аккаунттар
- `student@study.local`
- `teacher@study.local`
- `admin@study.local`

Құпиясөз: `StudyDemo-2026!`

Тек оқу демосында пайдаланыңыз.

## 5. Тоқтату және қайта іске қосу
- `STOP_WINDOWS.bat` — backend пен frontend процестерін тоқтатады.
- `START_WINDOWS.bat` — қайта іске қосады.
- `data\\studysubmit.sqlite` — жергілікті деректер қоры. Оны қолмен өшірмеңіз, егер тест деректерін жоғалтқыңыз келмесе.

## 6. Тестілеу
`RUN_TESTS_WINDOWS.bat` барлық development тәуелділіктерін орнатып, pytest және Bandit орындайды. Нәтижелер `reports\\final\\` бумасына жазылады.

## 7. №8 жүктемелік тест
Серверді іске қосқаннан кейін `RUN_LAB8_WINDOWS.bat` орындаңыз. Бұл API/БД/қауіпсіздік тексерістерін және 5, 20, 50, 100 виртуалды пайдаланушы сценарийлерін орындайды. Толық тест шамамен 9 минутқа созылады. Нәтижелер `reports\\lab8\\` ішінде сақталады.

## 8. Docker (тек ЛР №6)
Docker Desktop орнатылып, Engine іске қосылған кезде `START_DOCKER_WINDOWS.bat` және `STOP_DOCKER_WINDOWS.bat` файлдарын пайдаланыңыз.

## 9. Қателерді шешу
- `Python табылмады`: Python 3.12 орнатыңыз, `py -3.12 --version` командасын тексеріңіз.
- `pip` қатесі: интернетті тексеріп, `START_WINDOWS.bat` қайта орындаңыз.
- 8000 немесе 8501 порты бос емес: `STOP_WINDOWS.bat` орындаңыз, басқа серверді жабыңыз.
- Сервер ашылмаса: `logs\\backend-error.log` және `logs\\frontend-error.log` файлдарын қараңыз.
- PowerShell execution policy қатесі: BAT launcher PowerShell-ді `-ExecutionPolicy Bypass` параметрімен іске қосады; қолмен venv белсендіру міндетті емес.
- Браузерде API қатесі: алдымен `http://localhost:8000/health` ашып, `{"status":"ok"}` жауабын тексеріңіз.

## 10. Жобаны GitHub-қа жіберу
`git remote -v` арқылы репозиторийді тексеріңіз. Егер ол өз аккаунтыңызға тиесілі болмаса, GitHub-та жеке репозиторий жасап, `git remote set-url origin ...` командасын орындаңыз. `.venv` және SQLite файлдары Git-ке қосылмауы тиіс.


## Егер шықса `ModuleNotFoundError: defusedxml`
Бұл тәуелділік `requirements-runtime.txt` файлына енгізілді. Жаңартылған архивте бірінші іске қосу оны автоматты орнатады. Егер бұрын `.venv` жасалып, Streamlit қатесі шықса, `StudySubmit_Premium` бумасында PowerShell ашып, `\.venv\Scripts\python.exe -m pip install -r requirements-runtime.txt` командасын орындаңыз, содан кейін `START_WINDOWS.bat` қайта іске қосыңыз.
