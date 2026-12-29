@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
start "" http://localhost:4850
.venv\Scripts\python.exe asistan\sunucu.py
pause
