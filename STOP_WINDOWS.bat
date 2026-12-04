@echo off
call "%~dp0scripts\teacher_windows.bat" stop
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
