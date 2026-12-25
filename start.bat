@echo off
rem Starts ADA. The first run also sets up its Python packages.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv || (echo Python 3.11 or later is needed. & pause & exit /b 1)
)
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || (pause & exit /b 1)
start "" .venv\Scripts\pythonw ada.py
echo ADA is running. Look for its number in the system tray.
