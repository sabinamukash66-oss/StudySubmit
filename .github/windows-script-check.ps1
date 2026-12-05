$ErrorActionPreference = "Stop"
$directory = Join-Path $env:RUNNER_TEMP "studysubmit-script-check"
New-Item -ItemType Directory -Force -Path $directory | Out-Null
$source = Join-Path $directory "DockerFixture.cs"
$stub = Join-Path $directory "docker.exe"
@'
using System;
using System.IO;
class DockerFixture {
  static int Main(string[] args) {
    var command = String.Join(" ", args);
    File.AppendAllText(Environment.GetEnvironmentVariable("STUDYSUBMIT_SCRIPT_LOG"), command + Environment.NewLine);
    if (command == "info" && Environment.GetEnvironmentVariable("STUDYSUBMIT_SCRIPT_ENGINE_DOWN") == "1")
      return 1;
    if (command.Contains(" port frontend 8501")) Console.WriteLine("127.0.0.1:8501");
    return 0;
  }
}
'@ | Set-Content -LiteralPath $source
$compiler = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $compiler /nologo "/out:$stub" $source
if ($LASTEXITCODE -ne 0) { throw "Could not build the Windows Docker fixture" }
$env:PATH = "$directory;$env:PATH"
$env:STUDYSUBMIT_SKIP_BROWSER = "1"
$env:STUDYSUBMIT_SCRIPT_LOG = Join-Path $directory "invocations.txt"
$wrappers = @("START_WINDOWS.bat", "STOP_WINDOWS.bat", "RUN_TESTS_WINDOWS.bat")
foreach ($wrapper in $wrappers) {
  "" | cmd.exe /d /c $wrapper
  if ($LASTEXITCODE -ne 0) { throw "$wrapper exited $LASTEXITCODE" }
}
$trace = Get-Content -Raw -LiteralPath $env:STUDYSUBMIT_SCRIPT_LOG
foreach ($required in @("up --build -d --wait", "scripts.seed", " stop", "run --rm --no-deps backend python -m pytest")) {
  if (-not $trace.Contains($required)) { throw "Missing Docker invocation: $required" }
}
$env:STUDYSUBMIT_SCRIPT_ENGINE_DOWN = "1"
"" | cmd.exe /d /c START_WINDOWS.bat
if ($LASTEXITCODE -ne 1) { throw "Engine-down check failed, exit $LASTEXITCODE" }
Write-Host "PASS: all three Windows wrappers executed in cmd.exe with the Docker contract fixture."

exit 0
