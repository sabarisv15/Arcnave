# One-Click Windows Installer for ArcNave General Harness
# Sets up: WSL2 Ubuntu Sandbox (Bubblewrap) + OpenCode V2 Harness + Web/Desktop UI
param(
    [ValidateSet("", "muse15", "vllm", "adaption")]
    [string]$Provider = "",
    [string]$ModelUrl = "",
    [string]$ApiKey = "",
    [switch]$InstallDesktopApp,
    [switch]$NonInteractive
)

$ErrorActionPreference = "Stop"
$BundleRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$WorkspaceWin = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "ArcNave-Workspace"

function Write-Step([string]$Msg) {
    Write-Host ""
    Write-Host "==> $Msg" -ForegroundColor Cyan
}

function Get-UbuntuDistro {
    try {
        $raw = & wsl.exe -l -q 2>$null
        if ($LASTEXITCODE -ne 0 -or -not $raw) { return $null }
        $distros = $raw | ForEach-Object { ($_ -replace "`0", "").Trim() } | Where-Object { $_ -ne "" }
        foreach ($d in $distros) {
            if ($d -match "^Ubuntu") { return $d }
        }
        if ($distros.Count -gt 0) { return $distros[0] }
    } catch {}
    return $null
}

function Create-Shortcut([string]$ShortcutPath, [string]$TargetPath, [string]$WorkingDir, [string]$Description) {
    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
    $Shortcut.TargetPath = $TargetPath
    $Shortcut.WorkingDirectory = $WorkingDir
    $Shortcut.Description = $Description
    $Shortcut.IconLocation = "$env:SystemRoot\System32\SHELL32.dll,21"
    $Shortcut.Save()
}

Write-Host "=================================================================" -ForegroundColor Green
Write-Host "  ArcNave General Harness - Windows One-Click Installer" -ForegroundColor Green
Write-Host "  Includes: Linux Sandbox (WSL2+bwrap) + OpenCode V2 + UI" -ForegroundColor Green
Write-Host "=================================================================" -ForegroundColor Green

# 1. Verify WSL2 + Ubuntu
Write-Step "Step 1/5: Checking Windows Linux Sandbox (WSL2 + Ubuntu)..."
$wslCmd = Get-Command wsl.exe -ErrorAction SilentlyContinue
if (-not $wslCmd) {
    Write-Host "ERROR: WSL is not available on this Windows version. Windows 10 (2004+) or Windows 11 64-bit is required." -ForegroundColor Red
    exit 1
}

$distro = Get-UbuntuDistro
if (-not $distro) {
    Write-Host "WSL2 Ubuntu is not installed yet. Installing official Microsoft WSL2 + Ubuntu now..." -ForegroundColor Yellow
    Write-Host "(Windows may show a UAC Administrator prompt - please click Yes.)" -ForegroundColor Yellow
    Start-Process -FilePath "wsl.exe" -ArgumentList "--install -d Ubuntu" -Verb RunAs -Wait
    Write-Host ""
    Write-Host "IMPORTANT:" -ForegroundColor Yellow
    Write-Host "  1. If Windows asks to restart, please restart your PC now." -ForegroundColor Yellow
    Write-Host "  2. After reboot, Ubuntu will open once to ask for a Linux username & password." -ForegroundColor Yellow
    Write-Host "  3. Once Ubuntu finishes, double-click Install-ArcNave-Windows.bat again to finish setup." -ForegroundColor Yellow
    exit 0
}
Write-Host "Found WSL2 distro: $distro" -ForegroundColor Green

# Verify Ubuntu is initialized (not waiting for first-time username setup)
$testUser = & wsl.exe -d $distro -- bash -lc "whoami" 2>$null
if ($LASTEXITCODE -ne 0 -or -not $testUser) {
    Write-Host "Ubuntu is installed but needs first-time username setup." -ForegroundColor Yellow
    Write-Host "Opening Ubuntu now - set a username & password, close Ubuntu, then double-click Install-ArcNave-Windows.bat again." -ForegroundColor Yellow
    Start-Process -FilePath "wsl.exe" -ArgumentList "-d $distro"
    exit 0
}
Write-Host "WSL2 Ubuntu user ready: $($testUser.Trim())" -ForegroundColor Green

# 2. Choose model provider
Write-Step "Step 2/5: Configuring AI Model Provider (Gemma 4 31B)"
if (-not $Provider -and -not $NonInteractive) {
    Write-Host "Choose your Gemma 4 model backend:"
    Write-Host "  [1] Self-Hosted vLLM Server (Default - Offline / Local GPU Server)"
    Write-Host "  [2] Adaption Labs Hosted API (Quick Cloud Testing)"
    $choice = Read-Host "Enter 1 or 2 [default: 1]"
    if ($choice -eq "2") {
        $Provider = "adaption"
    } else {
        $Provider = "vllm"
    }
}
if (-not $Provider) { $Provider = "vllm" }

if ($Provider -eq "adaption") {
    if (-not $ApiKey -and -not $NonInteractive) {
        $ApiKey = Read-Host "Enter your ADAPTION_API_KEY (press Enter to set later)"
    }
} else {
    if (-not $ModelUrl -and -not $NonInteractive) {
        $ModelUrl = Read-Host "Enter your vLLM server URL [default: http://127.0.0.1:8000/v1]"
        if (-not $ModelUrl) { $ModelUrl = "http://127.0.0.1:8000/v1" }
    }
    if (-not $ApiKey -and -not $NonInteractive) {
        $ApiKey = Read-Host "Enter VLLM_API_KEY [default: local-offline-token]"
        if (-not $ApiKey) { $ApiKey = "local-offline-token" }
    }
}

# 3. Copy workspace folder & run WSL bootstrapper
Write-Step "Step 3/5: Installing Sandbox, OpenCode V2 Engine, OCR & Skills inside WSL2..."
if (-not (Test-Path $WorkspaceWin)) {
    New-Item -ItemType Directory -Path $WorkspaceWin -Force | Out-Null
}
Write-Host "Documents workspace ready: $WorkspaceWin" -ForegroundColor Green

$winPathEscaped = $BundleRoot.Replace("\", "\\")
$wslBundlePath = (& wsl.exe -d $distro -- wslpath -u "$winPathEscaped").Trim()
if ($LASTEXITCODE -ne 0 -or -not $wslBundlePath) {
    Write-Host "ERROR: Could not translate Windows path to WSL path: $BundleRoot" -ForegroundColor Red
    exit 1
}

# Copy bundle into WSL home so chmod/execution permissions & speed are native Linux
# Use single-quoted PowerShell here-string + LF line endings + positional args so paths/keys with spaces or $ never break
$wslInstallCmd = @'
set -euo pipefail
SRC_DIR="$1"
PROVIDER="$2"
MODEL_URL="$3"
API_KEY="$4"
mkdir -p "$HOME/.opencode-harness"
cp -a "$SRC_DIR/." "$HOME/.opencode-harness/"
chmod +x "$HOME/.opencode-harness/windows/wsl-bootstrap.sh" "$HOME/.opencode-harness/sandbox/"*.sh
bash "$HOME/.opencode-harness/windows/wsl-bootstrap.sh" "$HOME/.opencode-harness" "$PROVIDER" "$MODEL_URL" "$API_KEY"
'@ -replace "`r`n", "`n"

$argModelUrl = if ([string]::IsNullOrWhiteSpace($ModelUrl)) { "__EMPTY__" } else { $ModelUrl }
$argApiKey = if ([string]::IsNullOrWhiteSpace($ApiKey)) { "__EMPTY__" } else { $ApiKey }
& wsl.exe -d $distro -- bash -lc $wslInstallCmd _ $wslBundlePath $Provider $argModelUrl $argApiKey
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: WSL2 setup failed. Check the output above and re-run Install-ArcNave-Windows.bat." -ForegroundColor Red
    exit 1
}

# 4. Optional official OpenCode Windows Desktop App UI
Write-Step "Step 4/5: UI Setup (ArcNave Web UI + Optional Windows Desktop App)"
Write-Host "ArcNave Web UI is ready automatically (opens in Chrome/Edge via Start-ArcNave-UI.bat)." -ForegroundColor Green

$wantDesktop = $InstallDesktopApp.IsPresent
if (-not $wantDesktop -and -not $NonInteractive) {
    $ans = Read-Host "Also download & install official OpenCode Windows Desktop App (159 MB)? (y/N)"
    if ($ans -match "^[Yy]") { $wantDesktop = $true }
}
if ($wantDesktop) {
    $desktopInstaller = Join-Path $env:TEMP "opencode-desktop-win-x64.exe"
    Write-Host "Downloading official OpenCode V2 Desktop App..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri "https://opencode.ai/update/api/latest/desktop/opencode/opencode-desktop-win-x64.exe" -OutFile $desktopInstaller
    Write-Host "Launching official OpenCode Desktop installer..." -ForegroundColor Cyan
    Start-Process -FilePath $desktopInstaller -Wait
}

# 5. Create Windows Desktop & Start Menu shortcuts
Write-Step "Step 5/5: Creating Windows Desktop & Start Menu Shortcuts..."
$startBat = Join-Path $BundleRoot "Start-ArcNave-UI.bat"
$stopBat = Join-Path $BundleRoot "Stop-ArcNave-UI.bat"

$desktopDir = [Environment]::GetFolderPath("Desktop")
$startMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "ArcNave General Harness"
New-Item -ItemType Directory -Path $startMenuDir -Force | Out-Null

Create-Shortcut (Join-Path $desktopDir "ArcNave General Harness.lnk") $startBat $BundleRoot "Launch ArcNave General Harness (Sandboxed Web UI)"
Create-Shortcut (Join-Path $startMenuDir "ArcNave General Harness.lnk") $startBat $BundleRoot "Launch ArcNave General Harness (Sandboxed Web UI)"
Create-Shortcut (Join-Path $startMenuDir "Stop ArcNave General Harness.lnk") $stopBat $BundleRoot "Stop ArcNave General Harness background server"

Write-Host ""
Write-Host "=================================================================" -ForegroundColor Green
Write-Host "  INSTALLATION COMPLETE!" -ForegroundColor Green
Write-Host "  - Desktop shortcut : ArcNave General Harness" -ForegroundColor Green
Write-Host "  - Drop files into  : $WorkspaceWin" -ForegroundColor Green
Write-Host "=================================================================" -ForegroundColor Green

if (-not $NonInteractive) {
    $launchNow = Read-Host "Launch ArcNave UI now? (Y/n)"
    if (-not $launchNow -or $launchNow -match "^[Yy]") {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "start-ui.ps1")
    }
}
