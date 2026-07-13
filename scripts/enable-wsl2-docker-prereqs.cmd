@echo off
setlocal

net session >nul 2>&1
if not "%errorlevel%"=="0" (
  echo Requesting administrator permission...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -Verb RunAs -FilePath '%~f0'"
  exit /b
)

echo Enabling Windows features required by Docker Desktop WSL2 backend...
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart

echo Enabling hypervisor startup...
bcdedit /set hypervisorlaunchtype auto

echo Updating WSL and setting WSL2 as default...
wsl --update
wsl --set-default-version 2

echo.
echo Done. Please restart Windows, then run:
echo   E:\demo05_ros2_ws\scripts\docker-build.cmd
echo   E:\demo05_ros2_ws\scripts\docker-run.cmd -CheckOnly
echo.
pause
