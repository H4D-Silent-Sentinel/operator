@echo off
setlocal
cd /d "%~dp0"
if not "%DRONE_BACKEND%"=="" (
  set "TRACKER=%DRONE_BACKEND%"
) else if not "%VISUAL_TRACKER%"=="" (
  set "TRACKER=%VISUAL_TRACKER%"
) else (
  set "TRACKER=%~dp0..\drone-backend"
)
if not exist "%TRACKER%\.venv\Scripts\python.exe" (
  echo Set up the on-drone checkout first, in %TRACKER%
  echo   py -3.12 -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)
set "DRONE_BACKEND=%TRACKER%"
set "VISUAL_TRACKER=%TRACKER%"
set "PYTHONPATH=%TRACKER%;%PYTHONPATH%"
if exist "%~dp0desktop\node_modules\.bin\electron.cmd" (
  "%~dp0desktop\node_modules\.bin\electron.cmd" "%~dp0desktop"
) else (
  "%TRACKER%\.venv\Scripts\python.exe" "%TRACKER%\scripts\launch\start_desktop.py"
)
if errorlevel 1 (
  pause
  exit /b 1
)
