@echo off
cd /d "%~dp0"
"..\.venv\Scripts\python.exe" main.pyw
if errorlevel 1 pause
