@echo off
setlocal
cd /d "%~dp0"
set "PY=..\..\.venv\Scripts\python.exe"
if not exist "%PY%" (
 echo Place Dragon-Aerial in Toothless-2. The parent folder needs the existing .venv.
 pause
 exit /b 1
)
"%PY%" -c "import moderngl,glcontext" 2>nul
if errorlevel 1 (
 "%PY%" -m pip install --only-binary=:all: "moderngl>=5.10,<6"
 if errorlevel 1 goto failed
)
"%PY%" check_gpu.py
if errorlevel 1 goto failed
"%PY%" patch.py
if errorlevel 1 goto failed
echo Move the mouse onto the dragon to fly. Use the tray icon to quit.
call Preview.cmd
exit /b
:failed
echo Setup stopped. Check the output above before restarting.
pause
exit /b 1
