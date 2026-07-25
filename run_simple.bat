@echo off
cd /d "%~dp0"

REM Останавливаем старый сервер на порту 8000
>nul 2>&1 taskkill /f /fi "WINDOWTITLE eq KeeperHome Server"
for /f "tokens=5" %%p in ('>nul 2>&1 netstat -ano ^| findstr ":8000 .*LISTENING"') do (
  >nul 2>&1 taskkill /f /pid %%p
)

echo Starting KeeperHome...
python.exe -m uvicorn web.app:app --host 127.0.0.1 --port 8000 --log-level info
pause
