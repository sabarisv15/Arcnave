#!/usr/bin/env bash
# ==============================================================================
# ArcNave On-Demand VM Launcher (GCloud arcnave-gpu)
# Starts Muse Glimmer 1.5 + ArcNave Sandboxed Harness Server on 127.0.0.1:4096
# Connect from Windows Desktop App via SSH tunnel (Start-ArcNave-GCloud.bat)
# ==============================================================================
set -euo pipefail

REPO_DIR="${ARCNAVE_REPO_DIR:-$HOME/arcnave}"
WORKSPACE_DIR="${ARCNAVE_WORKSPACE_DIR:-$HOME/arcnave-workspace}"
PORT="${ARCNAVE_PORT:-4096}"
CFG_DIR="$HOME/.config/opencode"

mkdir -p "$WORKSPACE_DIR" "$CFG_DIR/skills" "$CFG_DIR/plugins"

# 1. Sync latest harness from local repo clone if present
if [ -d "$REPO_DIR/harness" ]; then
  if [ -d "$REPO_DIR/.git" ]; then
    git -C "$REPO_DIR" pull --ff-only >/dev/null 2>&1 || true
  fi
  cp "$REPO_DIR/harness/config/opencode.muse15.jsonc" "$CFG_DIR/opencode.jsonc"
  cp "$REPO_DIR/harness/config/AGENTS.md" "$CFG_DIR/AGENTS.md"
  rsync -a --delete "$REPO_DIR/harness/skills/" "$CFG_DIR/skills/"
  rsync -a --delete "$REPO_DIR/harness/plugins/" "$CFG_DIR/plugins/"
  echo "[arcnave-vm] Synced harness config, 14 skills, and per-session sandbox plugin."
fi

# 2. Verify Muse Glimmer 1.5 local endpoint on 127.0.0.1:8000
if curl -fsS http://127.0.0.1:8000/v1/models >/dev/null 2>&1; then
  echo "[arcnave-vm] Muse Glimmer 1.5 server is UP on http://127.0.0.1:8000"
else
  echo "[arcnave-vm] WARNING: Muse Glimmer 1.5 is not responding on http://127.0.0.1:8000 yet."
  echo "             Start your llama-server / Muse Glimmer 1.5 service first, then connect."
fi

# 3. Restart sandboxed ArcNave server on 127.0.0.1:4096 (per-session Bubblewrap isolation)
pkill -f "opencode serve" >/dev/null 2>&1 || true
sleep 1

RUN_SERVER="$REPO_DIR/harness/sandbox/run-server.sh"
if [ -x "$RUN_SERVER" ]; then
  echo "[arcnave-vm] Starting ArcNave Sandboxed Server on 127.0.0.1:${PORT} (workspace: ${WORKSPACE_DIR})..."
  exec bash "$RUN_SERVER" "$WORKSPACE_DIR" --host 127.0.0.1 --port "$PORT"
else
  echo "[arcnave-vm] Starting ArcNave Server on 127.0.0.1:${PORT} (workspace: ${WORKSPACE_DIR})..."
  export OPENCODE_SESSION_ISOLATION=1
  export OPENCODE_SANDBOX_ROOT="/tmp/opencode-sessions"
  export OPENCODE_WORKSPACE_DIR="$WORKSPACE_DIR"
  cd "$WORKSPACE_DIR"
  exec opencode serve --hostname 127.0.0.1 --port "$PORT"
fi
