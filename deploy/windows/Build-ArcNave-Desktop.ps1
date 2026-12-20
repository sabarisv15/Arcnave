# ==============================================================================
# Build ArcNave.exe natively on Windows x64 (uses official ui/START-HERE.md steps)
# Output: dist\ArcNave-Desktop-Windows-x64\ArcNave.exe (+ fonts & GCloud launcher)
# ==============================================================================
$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$DesktopDir = Join-Path $RepoRoot "ui\packages\desktop"
$StageDir = Join-Path $RepoRoot "dist\ArcNave-Desktop-Windows-x64"
$ZipPath = Join-Path $RepoRoot "dist\ArcNave-Desktop-Windows-x64.zip"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Building ArcNave Desktop for Windows (x64)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Ensure Rust / Cargo is available
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Write-Host "[!] Rust (rustup/cargo) not found. Install from https://rustup.rs/ (with Visual Studio C++ Build Tools), reopen terminal, and re-run." -ForegroundColor Yellow
    exit 1
}

if (Get-Command rustup -ErrorAction SilentlyContinue) {
    Write-Host "[1/3] Ensuring Rust 1.99.1 toolchain (per rust-toolchain.toml)..."
    rustup toolchain install 1.99.1
}

# 2. Build ArcNave.exe with exact ArcNave branding flags
Write-Host "[2/3] Compiling ArcNave.exe (release-quick)..."
Push-Location $DesktopDir
try {
    $env:OPENCODE_RUNE_WINDOW_TITLE = "ArcNave"
    $env:OPENCODE_RUNE_BUILD_CHANNEL = "stable"
    $env:OPENCODE_RUNE_VERSION = "2.6.4"
    $env:OPENCODE_VERSION = "2.6.4"
    cargo build --locked -p opencode-desktop --bin opencode-desktop --profile release-quick
    if ($LASTEXITCODE -ne 0) { throw "cargo build failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

# 3. Stage portable ArcNave Desktop folder + ZIP
Write-Host "[3/3] Staging portable bundle in $StageDir ..."
if (Test-Path $StageDir) { Remove-Item -Recurse -Force $StageDir }
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

Copy-Item (Join-Path $DesktopDir "target\release-quick\opencode-desktop.exe") (Join-Path $StageDir "ArcNave.exe")
Copy-Item -Recurse (Join-Path $RepoRoot "ui\runtime\fonts") (Join-Path $StageDir "fonts")
Copy-Item (Join-Path $PSScriptRoot "Start-ArcNave-GCloud.bat") $StageDir
Copy-Item (Join-Path $PSScriptRoot "Start-ArcNave-LAN.bat") $StageDir
Copy-Item (Join-Path $PSScriptRoot "Launch-ArcNave.bat") $StageDir
Copy-Item (Join-Path $PSScriptRoot "README.txt") $StageDir
Copy-Item (Join-Path $RepoRoot "LICENSE") (Join-Path $StageDir "LICENSE.txt")

Compress-Archive -Path "$StageDir\*" -DestinationPath $ZipPath -Force

Write-Host ""
Write-Host "DONE! Portable Windows Desktop App ready:" -ForegroundColor Green
Write-Host "  Folder : $StageDir"
Write-Host "  ZIP    : $ZipPath"
Write-Host ""
Write-Host "To connect to your GCloud VM sandbox, double-click Start-ArcNave-GCloud.bat inside that folder."
