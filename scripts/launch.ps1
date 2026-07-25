$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Definition)
$ServerUrl = "http://127.0.0.1:8000"

try {
    $conn = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
    if ($conn) { Stop-Process -Id ($conn | Select-Object -First 1).OwningProcess -Force -ErrorAction SilentlyContinue }
} catch {}

Start-Process "cmd.exe" -ArgumentList "/c", "cd /d `"$Root`" && python.exe -m uvicorn web.app:app --host 127.0.0.1 --port 8000 --log-level error" -WindowStyle Hidden

for ($i=0; $i -lt 15; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "$ServerUrl/api/health" -UseBasicParsing -TimeoutSec 2
        if ($r.StatusCode -eq 200) { break }
    } catch {}
}

$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$chrome = "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
if (Test-Path $edge) { Start-Process $edge "--app=$ServerUrl/","--no-first-run"; exit 0 }
if (Test-Path $chrome) { Start-Process $chrome "--app=$ServerUrl/","--no-first-run"; exit 0 }
Start-Process $ServerUrl
