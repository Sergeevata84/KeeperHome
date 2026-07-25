@echo off
REM KeeperHome — Desktop App Launcher
REM Запускает приложение в отдельном окне браузера без адресной строки
setlocal

set "ROOT=%~dp0.."
set "APP_DIR=%~dp0.."
set "PYTHONW=pythonw.exe"

REM Проверяем, что pythonw доступен
where %PYTHONW% >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ОШИБКА] pythonw.exe не найден. Установите Python 3.10+ и добавьте в PATH.
    pause
    exit /b 1
)

REM Запускаем сервер
cd /d "%ROOT%"
start /min "" "%PYTHONW%" -m uvicorn web.app:app --host 127.0.0.1 --port 8000 --log-level error

REM Ждём запуска сервера
echo Ожидание запуска сервера...
:waitloop
timeout /t 1 /nobreak >nul
powershell -command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/health' -UseBasicParsing -TimeoutSec 1; if ($r.StatusCode -eq 200) { exit 0 } } catch { exit 1 }" >nul 2>&1
if %ERRORLEVEL% neq 0 (
    set /a count+=1
    if !count! lss 15 goto waitloop
    echo [ОШИБКА] Сервер не запустился за 15 секунд.
    pause
    exit /b 1
)

REM Открываем в режиме приложения
start "" msedge.exe --app=http://127.0.0.1:8000/ --no-first-run
if %ERRORLEVEL% neq 0 (
    start "" chrome.exe --app=http://127.0.0.1:8000/ --no-first-run
)
if %ERRORLEVEL% neq 0 (
    REM Fallback — обычный браузер
    start http://127.0.0.1:8000/
)

echo.
echo KeeperHome запущен. Закройте окно браузера, когда закончите.
echo Для остановки сервера нажмите любую клавишу...
pause >nul

REM Останавливаем сервер
powershell -command "Stop-Process -Name pythonw -Force" >nul 2>&1
exit /b 0
