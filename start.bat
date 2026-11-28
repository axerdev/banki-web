@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Telepitsd a Python 3.12 vagy ujabb verziot a python.org oldalrol, Python Launcher opcioval.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto error
".venv\Scripts\python.exe" scripts\bootstrap.py %*
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
if errorlevel 1 goto error
exit /b 0
:error
echo.
echo Az inditas nem sikerult. Olvasd el a fenti hibauzenetet es az UTMUTATO.md fajlt.
pause
exit /b 1
