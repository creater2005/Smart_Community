@echo off
setlocal

set "MODE=%~1"
if "%MODE%"=="" set "MODE=--gui"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0docker-run-wslg.ps1" -Mode "%MODE%"
