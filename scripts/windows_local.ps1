param(
    [ValidateSet("start","stop","test","lab8")]
    [string]$Action = "start"
)
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root
$Venv = Join-Path $Root ".venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$RunDir = Join-Path $Root ".run"
$DataDir = Join-Path $Root "data"
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $RunDir,$DataDir,$LogDir | Out-Null

function Find-Python {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($version in @("3.12","3.11","3.13")) {
            & $launcher.Source "-$version" --version *> $null
            if ($LASTEXITCODE -eq 0) {
                & $launcher.Source "-$version" -m venv $Venv
                if ($LASTEXITCODE -eq 0) { return }
            }
        }
    }
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        & $python.Source --version
        if ($LASTEXITCODE -eq 0) {
            & $python.Source -m venv $Venv
            if ($LASTEXITCODE -eq 0) { return }
        }
    }
    throw "Python 3.11–3.13 табылмады. Python 3.12 орнатып, Python Launcher (py) белгісін қосыңыз."
}

function Ensure-Environment([switch]$Full) {
    if (-not (Test-Path $Python)) { Find-Python }
    & $Python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "pip жаңарту сәтсіз аяқталды." }
    $requirements = if ($Full) { "requirements.txt" } else { "requirements-runtime.txt" }
    & $Python -m pip install -r (Join-Path $Root $requirements)
    if ($LASTEXITCODE -ne 0) { throw "Тәуелділіктер орнатылмады. Интернетті тексеріп, қайта іске қосыңыз." }
}

function Wait-Http([string]$Url, [int]$Seconds = 60) {
    $until = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $until) {
        try {
            $response = Invoke-WebRequest -Uri $Url -TimeoutSec 2 -UseBasicParsing
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400) { return $true }
        } catch { Start-Sleep -Seconds 1 }
    }
    return $false
}

function Stop-StudySubmit {
    foreach ($name in @("backend.pid","frontend.pid")) {
        $file = Join-Path $RunDir $name
        if (Test-Path $file) {
            $idText = (Get-Content $file -Raw).Trim()
            if ($idText -match '^\d+$') {
                $proc = Get-Process -Id ([int]$idText) -ErrorAction SilentlyContinue
                if ($proc) {
                    & taskkill.exe /PID $proc.Id /T /F *> $null
                    if ($LASTEXITCODE -ne 0) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
                }
            }
            Remove-Item $file -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "StudySubmit процестері тоқтатылды. Деректер базасы сақталды."
}

switch ($Action) {
    "stop" {
        Stop-StudySubmit
        exit 0
    }
    "start" {
        Ensure-Environment
        $dbPath = Join-Path $DataDir "studysubmit.sqlite"
        $env:STUDYSUBMIT_DB = $dbPath
        $env:STUDYSUBMIT_DEMO_MODE = "1"
        & $Python -m scripts.seed --db $dbPath
        if ($LASTEXITCODE -ne 0) { throw "Оқу деректерін дайындау сәтсіз аяқталды." }

        if ((Wait-Http "http://127.0.0.1:8000/health" 2) -or (Wait-Http "http://127.0.0.1:8501/_stcore/health" 2)) {
            Write-Host "8000 немесе 8501 порты бос емес. Алдымен бұрынғы StudySubmit серверлерін тоқтатыңыз."
            Write-Host "Алдымен STOP_WINDOWS.bat орындаңыз немесе басқа серверді тоқтатыңыз."
            exit 2
        }

        $backendLog = Join-Path $LogDir "backend.log"
        $backendError = Join-Path $LogDir "backend-error.log"
        $backend = Start-Process -FilePath $Python -ArgumentList @("-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000") -WorkingDirectory $Root -PassThru -WindowStyle Hidden -RedirectStandardOutput $backendLog -RedirectStandardError $backendError
        Set-Content -Path (Join-Path $RunDir "backend.pid") -Value $backend.Id -Encoding ascii
        if (-not (Wait-Http "http://127.0.0.1:8000/health" 60)) {
            Stop-StudySubmit
            Get-Content $backendError -Tail 40 -ErrorAction SilentlyContinue
            throw "FastAPI сервері іске қосылмады. logs\backend-error.log файлын қараңыз."
        }

        $env:STUDYSUBMIT_API = "http://127.0.0.1:8000"
        $frontendLog = Join-Path $LogDir "frontend.log"
        $frontendError = Join-Path $LogDir "frontend-error.log"
        $frontend = Start-Process -FilePath $Python -ArgumentList @("-m","streamlit","run","app/frontend/ui.py","--server.address","127.0.0.1","--server.port","8501","--server.headless","true") -WorkingDirectory $Root -PassThru -WindowStyle Hidden -RedirectStandardOutput $frontendLog -RedirectStandardError $frontendError
        Set-Content -Path (Join-Path $RunDir "frontend.pid") -Value $frontend.Id -Encoding ascii
        if (-not (Wait-Http "http://127.0.0.1:8501/_stcore/health" 60)) {
            Stop-StudySubmit
            Get-Content $frontendError -Tail 40 -ErrorAction SilentlyContinue
            throw "Streamlit іске қосылмады. logs\frontend-error.log файлын қараңыз."
        }
        Write-Host ""
        Write-Host "StudySubmit іске қосылды:"
        Write-Host "  Интерфейс: http://localhost:8501"
        Write-Host "  Swagger:   http://localhost:8000/docs"
        Write-Host ""
        Write-Host "Демо тіркелгілер:"
        Write-Host "  student@study.local"
        Write-Host "  student.demo01@study.local"
        Write-Host "  student.demo02@study.local"
        Write-Host "  teacher@study.local"
        Write-Host "  teacher.demo01@study.local"
        Write-Host "  teacher.demo02@study.local"
        Write-Host "  admin@study.local"
        Write-Host "  Құпиясөз: StudyDemo-2026!"
        Start-Process "http://localhost:8501"
        exit 0
    }
    "test" {
        Ensure-Environment -Full
        & $Python -m pytest -v --junitxml=reports/final/windows-junit.xml --cov=app --cov-report=term --cov-report=html:reports/final/windows-coverage --cov-report=xml:reports/final/windows-coverage.xml
        if ($LASTEXITCODE -ne 0) { throw "pytest тесттері сәтсіз аяқталды." }
        & $Python -m bandit -r app -f json -o reports/final/windows-bandit.json
        if ($LASTEXITCODE -ne 0) { throw "Bandit тексерісінде ескерту/қате бар. Есепті тексеріңіз." }
        Write-Host "pytest және Bandit тексерістері аяқталды."
        exit 0
    }
    "lab8" {
        Ensure-Environment -Full
        if (-not (Wait-Http "http://127.0.0.1:8000/health" 2)) {
            throw "Алдымен START_WINDOWS.bat арқылы серверді іске қосыңыз."
        }
        & $Python -m scripts.final_checks --host "http://127.0.0.1:8000"
        if ($LASTEXITCODE -ne 0) { throw "API, дерекқор немесе қауіпсіздік интеграциялық тексеруі сәтсіз аяқталды." }
        Write-Host "Locust сценарийлері: 5/60s, 20/120s, 50/180s, 100/180s."
        & $Python -m scripts.load
        if ($LASTEXITCODE -ne 0) { throw "Жүктемелік тестілеу аяқталмады." }
        Write-Host "Нәтижелер reports\lab8 және reports\lab8\load ішінде сақталды."
        exit 0
    }
}
