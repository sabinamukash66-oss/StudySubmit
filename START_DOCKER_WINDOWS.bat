@echo off
chcp 65001 >nul
cd /d "%~dp0"
where docker >nul 2>nul || (echo Docker Desktop орнатылмаған. & pause & exit /b 1)
docker info >nul 2>nul || (echo Docker Desktop ашып, Engine іске қосылғанын күтіңіз. & pause & exit /b 1)
docker compose -f docker-compose.yml -f compose.demo.yml up --build -d --wait --wait-timeout 300
if errorlevel 1 (echo Docker Compose іске қосылмады. & pause & exit /b 1)
docker compose -f docker-compose.yml -f compose.demo.yml exec -T backend python -m scripts.seed --db /srv/data/studysubmit.sqlite
if errorlevel 1 (echo Демо деректерін дайындау сәтсіз аяқталды. & pause & exit /b 1)
start "" "http://localhost:8501"
echo Frontend: http://localhost:8501
echo Swagger: http://localhost:8000/docs
pause
