#Requires -Version 5.1
<#
.SYNOPSIS
    KeeperHome — Desktop App Launcher
.DESCRIPTION
    Запускает KeeperHome как полноценное приложение в отдельном окне
    без адресной строки браузера. Создаёт иконку на рабочем столе.
#>

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$PythonExe = "pythonw.exe"
$ServerUrl = "http://127.0.0.1:8000"

# Проверка Python
if (-not (Get-Command $PythonExe -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] pythonw.exe не найден. Установите Python 3.10+ и добавьте в PATH." -ForegroundColor Red
    Read-Host "Нажмите Enter для выхода"
    exit 1
}

# Запуск сервера
$ServerProcess = Start-Process -FilePath $PythonExe -ArgumentList "-m uvicorn web.app:app --host 127.0.0.1 --port 8000 --log-level error" -WorkingDirectory $Root -WindowStyle Hidden -PassThru

Write-Host "Ожидание запуска сервера..." -ForegroundColor Cyan

$Ready = $false
for ($i = 0; $i -lt 15; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "$ServerUrl/api/health" -UseBasicParsing -TimeoutSec 1
        if ($r.StatusCode -eq 200) { $Ready = $true; break }
    } catch {}
}

if (-not $Ready) {
    Write-Host "[ERROR] Сервер не запустился за 15 секунд." -ForegroundColor Red
    if ($ServerProcess -and !$ServerProcess.HasExited) { $ServerProcess.Kill() }
    Read-Host "Нажмите Enter для выхода"
    exit 1
}

Write-Host "KeeperHome запущен! Открываю приложение..." -ForegroundColor Green

# Попытка открыть в Edge/Chrome app-mode
$Browsers = @(
    @{ Name = "msedge.exe"; Args = @("--app=$ServerUrl/", "--no-first-run") }
    @{ Name = "chrome.exe"; Args = @("--app=$ServerUrl/", "--no-first-run") }
)

$Opened = $false
foreach ($b in $Browsers) {
    $BrowserPath = Get-Command $b.Name -ErrorAction SilentlyContinue
    if ($BrowserPath) {
        Start-Process -FilePath $BrowserPath.Source -ArgumentList $b.Args
        $Opened = $true
        break
    }
}

if (-not $Opened) {
    Start-Process $ServerUrl
}

Write-Host "`nПриложение работает в фоне. Нажмите любую клавишу для остановки..." -ForegroundColor Cyan
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Остановка сервера
if ($ServerProcess -and !$ServerProcess.HasExited) {
    $ServerProcess.Kill()
}
Write-Host "KeeperHome остановлен." -ForegroundColor Yellow
