@echo off
rem Builds dist\ADA.exe, the single-file app.
cd /d "%~dp0.."
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements-dev.txt || exit /b 1
.venv\Scripts\python -m PyInstaller --noconfirm --clean --log-level WARN --onefile --windowed --name ADA --add-data "backend\dashboard;backend\dashboard" --collect-submodules winrt --collect-submodules sarvamai ada.py
