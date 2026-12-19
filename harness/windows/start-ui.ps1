# Launch ArcNave General Harness (Sandboxed WSL2 Server + ArcNave UI)
$ErrorActionPreference = "Stop"
$WorkspaceWin = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "ArcNave-Workspace"
if (-not (Test-Path $WorkspaceWin)) {
    New-Item -ItemType Directory -Path $WorkspaceWin -Force | Out-Null
}

function Get-UbuntuDistro {
    $raw = & wsl.exe -l -q 2>$null
    $distros = $raw | ForEach-Object { ($_ -replace "`0", "").Trim() } | Where-Object { $_ -ne "" }
    foreach ($d in $distros) {
        if ($d -match "^Ubuntu") { return $d }
    }
    if ($distros.Count -gt 0) { return $distros[0] }
    return $null
}

$distro = Get-UbuntuDistro
if (-not $distro) {
    Write-Host "ERROR: WSL2 Ubuntu not found. Please run Install-ArcNave-Windows.bat first." -ForegroundColor Red
    exit 1
}

$winPathEscaped = $WorkspaceWin.Replace("\", "\\")
$wslWorkspace = (& wsl.exe -d $distro -- wslpath -u "$winPathEscaped").Trim()

Write-Host "Starting ArcNave General Harness inside WSL2 ($distro)..." -ForegroundColor Cyan
Write-Host "Workspace folder: $WorkspaceWin" -ForegroundColor Cyan

$launchScript = @'
set -euo pipefail
WS_DIR="$1"
export PATH="$HOME/.opencode/bin:$HOME/.local/bin:$PATH"
if [[ -f "$HOME/.config/opencode/env.sh" ]]; then
  source "$HOME/.config/opencode/env.sh"
fi
cd "$WS_DIR"
opencode service start >/dev/null
opencode pair
'@ -replace "`r`n", "`n"

$pairOutput = & wsl.exe -d $distro -- bash -lc $launchScript _ $wslWorkspace 2>&1
$pairText = ($pairOutput | Out-String)
Write-Host $pairText

$urlMatch = [regex]::Match($pairText, "https?://127\.0\.0\.1:[0-9]+/auth/connect/[^\s]+")
if (-not $urlMatch.Success) {
    $urlMatch = [regex]::Match($pairText, "https?://127\.0\.0\.1:[0-9]+[^\s]*")
}

if ($urlMatch.Success) {
    $uiUrl = $urlMatch.Value
    Write-Host "Opening ArcNave Web UI in your browser..." -ForegroundColor Green
    Write-Host "URL (also works in ArcNave Desktop App): $uiUrl" -ForegroundColor Yellow
    Start-Process $uiUrl
} else {
    Write-Host "Server started. Open http://127.0.0.1:49374 in your browser." -ForegroundColor Yellow
    Start-Process "http://127.0.0.1:49374"
}
