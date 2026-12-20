@echo off
cd /d "%~dp0"
if not exist "..\.venv\Scripts\python.exe" (
 echo Place Toothless-2 inside your existing project folder, next to main.pyw.
 pause
 exit /b 1
)
"..\.venv\Scripts\python.exe" install.py
if errorlevel 1 (
 echo Installation stopped. Review the error above.
 pause
 exit /b 1
)
call Start.cmd
