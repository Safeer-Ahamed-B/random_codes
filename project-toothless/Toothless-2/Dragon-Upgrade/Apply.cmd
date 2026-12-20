@echo off
cd /d "%~dp0"
if not exist "..\..\.venv\Scripts\python.exe" (
 echo Move the Dragon-Upgrade folder inside Toothless-2 first.
 pause
 exit /b 1
)
"..\..\.venv\Scripts\python.exe" patch.py
if errorlevel 1 (
 pause
 exit /b 1
)
echo Press Enter to preview the new dragon. Use the tray icon to quit.
pause
call Preview.cmd
