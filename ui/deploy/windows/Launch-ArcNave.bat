@echo off
setlocal
set "APP_DIR=%~dp0"
set "ARCNAVE_REMOTE_FILES=1"
set "OPENCODE_DISABLE_AUTOUPDATE=1"
set "OPENCODE_RUNE_OTEL=0"
start "" "%APP_DIR%ArcNave.exe" --server http://127.0.0.1:4096 --color-theme arcnave --scheme light --tab-layout vertical --ui-font "Curious Sans"
exit /b 0
