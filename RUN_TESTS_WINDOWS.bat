@echo off
call "%~dp0scripts\teacher_windows.bat" test
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
