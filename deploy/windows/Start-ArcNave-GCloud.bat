@echo off
setlocal EnableExtensions
title ArcNave Desktop — GCloud Connect

set "APP_DIR=%~dp0"
set "VM_NAME=arcnave-gpu"
set "VM_ZONE=europe-north1-b"
set "VM_PROJECT=project-fd533b92-291e-41b8-a13"
set "LOCAL_PORT=4096"

echo ============================================================
echo   ArcNave Desktop — Connecting to GCloud VM (%VM_NAME%)
echo ============================================================
echo.

where gcloud >nul 2>&1
if errorlevel 1 (
    echo [!] Google Cloud CLI (gcloud) not found in PATH.
    echo     Install Google Cloud CLI or open your own SSH tunnel to port %LOCAL_PORT%,
    echo     then double-click Launch-ArcNave.bat.
    pause
    exit /b 1
)

echo [1/2] Opening secure SSH tunnel (127.0.0.1:%LOCAL_PORT% -> %VM_NAME%:%LOCAL_PORT%)...
start "ArcNave GCloud Tunnel (keep open while using ArcNave)" cmd /c ^
  "gcloud compute ssh %VM_NAME% --zone=%VM_ZONE% --project=%VM_PROJECT% -- -N -L %LOCAL_PORT%:127.0.0.1:%LOCAL_PORT%"

echo       Waiting for ArcNave sandboxed server on http://127.0.0.1:%LOCAL_PORT% ...
powershell -NoProfile -Command ^
  "$ok = $false; for ($i=0; $i -lt 30; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:%LOCAL_PORT%/api/global/health' -TimeoutSec 2; if ($r.StatusCode -eq 200) { $ok = $true; break } } catch { try { $t = New-Object System.Net.Sockets.TcpClient('127.0.0.1', %LOCAL_PORT%); $t.Close(); $ok = $true; break } catch {} }; Start-Sleep -Seconds 1 }; if (-not $ok) { exit 1 }"

if errorlevel 1 (
    echo.
    echo [!] Could not reach ArcNave server on port %LOCAL_PORT%.
    echo     Make sure %VM_NAME% is RUNNING and start-arcnave-vm.sh is running on the VM.
    echo     Launching ArcNave Desktop anyway so you can retry from Settings ^> Servers...
)

echo [2/2] Launching ArcNave Desktop...
start "" "%APP_DIR%ArcNave.exe" --server http://127.0.0.1:%LOCAL_PORT% --color-theme arcnave --scheme light --tab-layout vertical --ui-font "Curious Sans"
exit /b 0
