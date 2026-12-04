@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
where docker >nul 2>nul || goto missing
docker compose version >nul 2>nul || goto missing
docker info >nul 2>nul || goto engine
if /i "%~1"=="start" goto start
if /i "%~1"=="stop" goto stop
if /i "%~1"=="test" goto test
echo Белгісіз пәрмен.
exit /b 2
:start
echo StudySubmit қызметтері іске қосылып жатыр.
docker compose -f docker-compose.yml -f compose.demo.yml up --build -d --wait --wait-timeout 300 || goto failure
docker compose -f docker-compose.yml -f compose.demo.yml exec -T backend python -m scripts.seed --db /srv/data/studysubmit.sqlite || goto failure
for /f "tokens=2 delims=:" %%P in ('docker compose -f docker-compose.yml -f compose.demo.yml port frontend 8501') do set "WEB_PORT=%%P"
if not defined WEB_PORT goto failure
echo StudySubmit дайын. http://localhost:%WEB_PORT%
if not "%STUDYSUBMIT_SKIP_BROWSER%"=="1" start "" "http://localhost:%WEB_PORT%"
exit /b 0
:stop
docker compose -f docker-compose.yml -f compose.demo.yml stop || goto failure
echo Қызметтер тоқтатылды. Деректер сақталды.
exit /b 0
:test
docker compose -f docker-compose.yml -f compose.demo.yml build backend || goto failure
docker compose -f docker-compose.yml -f compose.demo.yml run --rm --no-deps backend python -m pytest -v -p no:cacheprovider || goto failure
exit /b 0
:missing
echo Docker және Docker Compose қажет.
exit /b 1
:engine
echo Docker Engine қолжетімсіз. Docker Desktop ашып, іске қосылуын күтіңіз.
exit /b 1
:failure
echo Әрекет аяқталмады. Жоғарыдағы Docker хабарламасын қараңыз.
exit /b 1
