@echo off
call "%~dp0scripts\teacher_windows.bat" start
if errorlevel 1 (
  echo.
  echo Іске қосу сәтсіз аяқталды. Қате хабарламасын оқыңыз.
)
pause
