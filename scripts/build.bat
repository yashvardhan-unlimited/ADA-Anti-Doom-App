@echo off
rem Builds the app in dist\ADA and its installer, dist\ADA-Setup.exe.
cd /d "%~dp0.."
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements-dev.txt || exit /b 1
.venv\Scripts\python -m PyInstaller --noconfirm --clean --log-level WARN --windowed --name ADA --icon assets\ada.ico --add-data "backend\dashboard;backend\dashboard" --add-data "backend\languages;backend\languages" --add-data "assets;assets" --collect-submodules winrt --collect-submodules sarvamai ada.py || exit /b 1

rem The installer needs Inno Setup 6: winget install JRSoftware.InnoSetup
for %%p in ("build\inno" "%LOCALAPPDATA%\Programs\Inno Setup 6" "%ProgramFiles(x86)%\Inno Setup 6") do if exist "%%~p\ISCC.exe" set "ISCC=%%~p\ISCC.exe"
if not defined ISCC (echo Inno Setup 6 is missing, so there is no installer. & exit /b 1)
"%ISCC%" /Q scripts\ada.iss || exit /b 1
echo Made dist\ADA-Setup.exe
