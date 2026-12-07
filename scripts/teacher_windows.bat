@echo off
chcp 65001 >nul
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows_local.ps1" -Action %1
exit /b %ERRORLEVEL%
