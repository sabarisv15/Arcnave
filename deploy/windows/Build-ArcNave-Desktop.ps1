# ==============================================================================
# Build ArcNave.exe natively on Windows x64 (offline-first desktop build)
# Output:
#   dist\ArcNave-Desktop-Windows-x64\ArcNave.exe (+ fonts & launchers)
#   dist\ArcNave-Desktop-Windows-x64.zip
#   dist\ArcNave-<VERSION>-Windows-x64-Setup.exe (when Inno Setup 6 is installed)
# ==============================================================================
param(
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$Version = (Get-Content "$PSScriptRoot\upstream-version.txt" -Raw).Trim().TrimStart('v')
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'Invalid desktop version' }

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$DesktopDir = Join-Path $RepoRoot "ui\packages\desktop"
$StageDir = Join-Path $RepoRoot "dist\ArcNave-Desktop-Windows-x64"
$ZipPath = Join-Path $RepoRoot "dist\ArcNave-Desktop-Windows-x64.zip"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Building ArcNave Desktop for Windows (x64) v$Version" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Ensure Rust / Cargo is available
if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Write-Host "[!] Rust (rustup/cargo) not found. Install from https://rustup.rs/ (with Visual Studio C++ Build Tools), reopen terminal, and re-run." -ForegroundColor Yellow
    exit 1
}

if (Get-Command rustup -ErrorAction SilentlyContinue) {
    $Toolchain = (Select-String -Path (Join-Path $DesktopDir "rust-toolchain.toml") -Pattern 'channel\s*=\s*"([^"]+)"').Matches[0].Groups[1].Value
    if ($Toolchain) {
        Write-Host "[1/3] Ensuring Rust $Toolchain toolchain (per rust-toolchain.toml)..."
        rustup toolchain install $Toolchain
    }
}

# 2. Build ArcNave.exe with ArcNave release branding flags
Write-Host "[2/3] Compiling ArcNave.exe (release-quick)..."
Push-Location $DesktopDir
try {
    $env:OPENCODE_RUNE_WINDOW_TITLE = "ArcNave"
    $env:OPENCODE_RUNE_BUILD_CHANNEL = "stable"
    $env:OPENCODE_RUNE_VERSION = "$Version"
    $env:OPENCODE_VERSION = "$Version"
    cargo build -p opencode-desktop --bin opencode-desktop --profile release-quick
    if ($LASTEXITCODE -ne 0) { throw "cargo build failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

# 3. Stage portable ArcNave Desktop folder + ZIP
Write-Host "[3/3] Staging portable bundle in $StageDir ..."
if (Test-Path $StageDir) { Remove-Item -Recurse -Force $StageDir }
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

Copy-Item (Join-Path $DesktopDir "target\release-quick\opencode-desktop.exe") (Join-Path $StageDir "ArcNave.exe")
if (Test-Path (Join-Path $RepoRoot "ui\runtime\fonts")) {
    Copy-Item -Recurse (Join-Path $RepoRoot "ui\runtime\fonts") (Join-Path $StageDir "fonts")
}
Copy-Item (Join-Path $PSScriptRoot "Start-ArcNave-GCloud.bat") $StageDir
Copy-Item (Join-Path $PSScriptRoot "Start-ArcNave-LAN.bat") $StageDir
Copy-Item (Join-Path $PSScriptRoot "Launch-ArcNave.bat") $StageDir
Copy-Item (Join-Path $PSScriptRoot "README.txt") $StageDir
Copy-Item (Join-Path $RepoRoot "LICENSE") (Join-Path $StageDir "LICENSE.txt")
Copy-Item "$DesktopDir\apps\desktop\assets\arcnave\icon.ico" "$StageDir\ArcNave.ico"
Copy-Item "$DesktopDir\LICENSE","$DesktopDir\THIRD_PARTY_NOTICES.md","$RepoRoot\ui\LICENSE-Lucide.txt" $StageDir

if (-not $SkipInstaller) {
    $release = Invoke-RestMethod "https://api.github.com/repos/anomalyco/opencode/releases/tags/v$Version"
    $asset = $release.assets | Where-Object name -eq 'opencode-windows-x64-baseline.zip'
    if ($asset.digest -notmatch '^sha256:[0-9a-f]{64}$') { throw 'Missing upstream CLI digest' }
    $work = Join-Path $RepoRoot "dist\installer-$Version"
    New-Item -ItemType Directory -Force -Path $work | Out-Null
    $cli = Join-Path $work 'cli.zip'
    Invoke-WebRequest $asset.browser_download_url -OutFile $cli
    if ("sha256:$((Get-FileHash $cli).Hash)" -ne $asset.digest) { throw 'Unexpected CLI digest' }
    Expand-Archive $cli "$work\cli" -Force
    Copy-Item "$work\cli\opencode.exe" "$StageDir\ArcNave-CLI.exe"

    $compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1
    if (!$compiler) { $compiler = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Inno Setup 6\ISCC.exe' }
    if (!(Test-Path $compiler)) { throw 'Install Inno Setup 6 to produce the Windows installer' }
    $spec = (Get-Content "$PSScriptRoot\ArcNave.iss" -Raw).Replace('@VERSION@',$Version)
    $spec.Replace('payload\',"$StageDir\").Replace('OutputDir=.',"OutputDir=$RepoRoot\dist") | Set-Content "$work\setup.iss" -Encoding utf8
    & $compiler "$work\setup.iss"
    if ($LASTEXITCODE) { throw 'Installer build failed' }
}

Compress-Archive -Path "$StageDir\*" -DestinationPath $ZipPath -Force

Write-Host ""
Write-Host "DONE. Portable Windows Desktop App ready:" -ForegroundColor Green
Write-Host "  Folder : $StageDir"
Write-Host "  ZIP    : $ZipPath"
