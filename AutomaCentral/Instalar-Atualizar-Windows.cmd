@echo off
cd /d "%~dp0"
echo AutomaCentral 0.6.5 - Instalacao ou atualizacao
echo Encerre o servidor e o Agent antes de atualizar.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Instalar-Atualizar-Windows.ps1"
if errorlevel 1 (echo Falha na instalacao. Confira a mensagem acima.)
pause
