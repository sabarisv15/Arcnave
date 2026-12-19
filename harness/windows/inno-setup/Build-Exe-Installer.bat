@echo off
setlocal
title Build ArcNave Windows .exe Installer (Inno Setup 6)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
    echo ERROR: Inno Setup 6 was not found on this PC.
    echo Download and install free Inno Setup 6 from: https://jrsoftware.org/isinfo.php
    echo Then double-click this script again.
    pause
    exit /b 1
)

echo Compiling single ArcNave Windows .exe installer with Inno Setup 6...
"%ISCC%" "%~dp0ArcNave-General-Harness.iss"
if errorlevel 1 (
    echo.
    echo ERROR: Inno Setup compilation failed.
    pause
    exit /b 1
)

echo.
echo SUCCESS. Single installer built at:
echo   %~dp0output\ArcNave-General-Harness-Setup.exe
echo.
pause
