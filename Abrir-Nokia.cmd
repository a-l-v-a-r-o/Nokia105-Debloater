@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto error
)
".venv\Scripts\python.exe" -c "import PySide6.QtWidgets" 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
)
".venv\Scripts\python.exe" nokia_menu.py %*
if errorlevel 1 goto error
exit /b 0
:error
echo No se pudo iniciar Nokia 105. Comprueba Python 3.12 y las dependencias.
pause
exit /b 1
