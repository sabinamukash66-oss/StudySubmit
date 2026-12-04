@echo off
call "%~dp0scripts\teacher_windows.bat" start
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
