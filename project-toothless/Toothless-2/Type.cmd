@echo off
cd /d "%~dp0"
"..\.venv\Scripts\python.exe" typed.py
if errorlevel 1 pause
