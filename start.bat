@echo off
title KeeperHome
cd /d "%~dp0"

echo.
echo   KeeperHome - Хранитель дома
echo   Starting server...
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo   ERROR: Python not found!
    echo   Install Python 3.10+ and add to PATH
    pause
    exit /b 1
)

echo   Starting uvicorn...
start "" /min python -m uvicorn web.app:app --host 127.0.0.1 --port 8000 --log-level error

echo   Waiting for server...
timeout /t 3 /nobreak >nul

echo   Opening browser...
start "" "http://127.0.0.1:8000"

echo.
echo   Server running at http://127.0.0.1:8000
echo   To stop: close the Python process in Task Manager
echo.
pause
