@echo off
cd /d "%~dp0"
where py >nul 2>&1 || (echo Instale Python 3.10 ou superior e tente novamente. & pause & exit /b 1)
py -3 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
echo Instalacao concluida. Execute Iniciar.cmd.
pause
