@echo off
cd /d "%~dp0.."
"..\.venv\Scripts\python.exe" -c "from PyQt6.QtWidgets import QApplication,QMenu,QSystemTrayIcon; from PyQt6.QtGui import QIcon; from ui.dragon_overlay import Dragon; app=QApplication([]); d=Dragon(); d.show(); t=QSystemTrayIcon(QIcon(d.grab()),app); m=QMenu(); m.addAction('Fly').triggered.connect(lambda: d.set_state('LISTENING')); m.addAction('Breathe fire').triggered.connect(lambda: d.set_state('FIRING')); m.addAction('Quit preview').triggered.connect(app.quit); t.setContextMenu(m); t.show(); app.exec()"
if errorlevel 1 pause
