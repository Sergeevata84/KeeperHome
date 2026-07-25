@echo off
chcp 65001 >nul 2>&1
title KeeperHome
echo Запуск KeeperHome...
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ОШИБКА: Python не установлен!
    echo Скачай с https://python.org
    pause
    exit /b 1
)

:: Start server and open browser
echo Сервер запускается на http://127.0.0.1:8000
echo.

start "" /b python -m uvicorn web.app:app --host 127.0.0.1 --port 8000

:: Wait for server to start
timeout /t 3 /nobreak >nul 2>&1

:: Open browser
start http://127.0.0.1:8000

echo.
echo KeeperHome запущен! Браузер откроется автоматически.
echo Чтобы остановить — закрой это окно.
echo.
pause
