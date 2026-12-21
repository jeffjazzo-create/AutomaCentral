@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy RemoteSigned -WindowStyle Hidden -File "%~dp0Tray.ps1"
