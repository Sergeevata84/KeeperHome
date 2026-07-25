<#
.SYNOPSIS
    Установка KeeperHome на рабочий стол
.DESCRIPTION
    Создаёт ярлык на рабочем столе для запуска KeeperHome одним щелчком.
    Запускать однократно после установки.
#>

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptName | Split-Path -Parent
$Desktop = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $Desktop "KeeperHome.lnk"
$LauncherPath = Join-Path $Root "scripts\keeperhome.ps1"

# Создаём WScript.Shell COM-объект для ярлыка
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "powershell.exe"
$Shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$LauncherPath`""
$Shortcut.Description = "KeeperHome — Хранитель дома. Персональный семейный ассистент."
$Shortcut.WorkingDirectory = $Root
$Shortcut.IconLocation = "$env:SystemRoot\System32\imageres.dll,195"
$Shortcut.WindowStyle = 7  # Minimized
$Shortcut.Save()

Write-Host "✅ Ярлык создан на рабочем столе: $ShortcutPath" -ForegroundColor Green
Write-Host "Просто дважды щёлкните KeeperHome.lnk для запуска!" -ForegroundColor Cyan
