@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0docker-build.ps1" %*
