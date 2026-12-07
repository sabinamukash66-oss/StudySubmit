$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$required = @(
  "START_WINDOWS.bat",
  "STOP_WINDOWS.bat",
  "RUN_TESTS_WINDOWS.bat",
  "RUN_LAB8_WINDOWS.bat",
  "scripts/teacher_windows.bat",
  "scripts/windows_local.ps1",
  "requirements-runtime.txt"
)
foreach ($relative in $required) {
  $path = Join-Path $root $relative
  if (-not (Test-Path -LiteralPath $path)) { throw "Missing Windows project file: $relative" }
}
$runner = Get-Content -Raw -LiteralPath (Join-Path $root "scripts/windows_local.ps1")
foreach ($token in @("python.exe","requirements-runtime.txt","scripts.seed","uvicorn","streamlit","pytest","bandit","scripts.load")) {
  if (-not $runner.Contains($token)) { throw "Windows launcher is missing expected action: $token" }
}
$start = Get-Content -Raw -LiteralPath (Join-Path $root "START_WINDOWS.bat")
if ($start -notmatch "teacher_windows.bat.*start") { throw "START_WINDOWS.bat is not wired to the local runner." }
Write-Host "PASS: Windows local launch, stop, test and Lab 8 scripts are present."
