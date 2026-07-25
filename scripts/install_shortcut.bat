@echo off
REM KeeperHome — установка ярлыка на рабочий стол с иконкой домика
setlocal

set "ROOT=%~dp0.."
set "DESKTOP=%USERPROFILE%\Desktop"
set "SHORTCUT=%DESKTOP%\KeeperHome.lnk"
set "LAUNCHER=%ROOT%\run.bat"
set "ICON=%ROOT%\web\static\icon.ico"

if not exist "%LAUNCHER%" (
    echo [ОШИБКА] Не найден файл запуска: %LAUNCHER%
    pause
    exit /b 1
)

if not exist "%ICON%" (
    echo [ПРЕДУПРЕЖДЕНИЕ] Не найдена иконка, будет стандартная
    set "ICON=%SystemRoot%\System32\imageres.dll,195"
)

powershell -NoProfile -Command ^
    $WshShell = New-Object -ComObject WScript.Shell; ^
    $sc = $WshShell.CreateShortcut('%SHORTCUT%'); ^
    $sc.TargetPath = '%LAUNCHER%'; ^
    $sc.WorkingDirectory = '%ROOT%'; ^
    $sc.Description = 'KeeperHome — Хранитель дома. Семейный ассистент.'; ^
    $sc.IconLocation = '%ICON%'; ^
    $sc.Save()

if exist "%SHORTCUT%" (
    echo.
    echo   Ярлык создан на рабочем столе!
    echo.
    echo   Иконка: домик ^(фиолетовый^)
    echo   Запуск: двойной щелчок
    echo.
) else (
    echo [ОШИБКА] Не удалось создать ярлык.
    pause
    exit /b 1
)

pause
