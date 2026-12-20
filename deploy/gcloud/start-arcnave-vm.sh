#!/usr/bin/env bash
# ==============================================================================
# ArcNave On-Demand VM / Server Launcher (Linux GPU Host)
# Syncs General Harness, runs preflight checks, verifies Muse Glimmer 1.5 on
# 127.0.0.1:8080, and starts the sandboxed ArcNave server on 127.0.0.1:4096.
# ==============================================================================
set -euo pipefail

[[ -f /etc/arcnave/arcnave.env ]] && set -a && source /etc/arcnave/arcnave.env && set +a

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${ARCNAVE_REPO_DIR:-$(cd "$SCRIPT_DIR/../.." && pwd)}"
WORKSPACE_DIR="${ARCNAVE_WORKSPACE_DIR:-${ARCNAAVE_WORKSPACE:-$HOME/arcnave-workspace}}"
HOST="${OPENCODE_HOST:-127.0.0.1}"
PORT="${ARCNAVE_PORT:-${OPENCODE_PORT:-4096}}"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"

export MUSE_BASE_URL="${MUSE_BASE_URL:-http://127.0.0.1:8080/v1}"
export MUSE_API_KEY="${MUSE_API_KEY:-arcnave-local}"
export OPENCODE_SESSION_ROOT="${OPENCODE_SESSION_ROOT:-/tmp/opencode-sessions}"
export OPENCODE_SESSION_BWRAP="${OPENCODE_SESSION_BWRAP:-auto}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-4}"
export OPENCODE_LOG_LEVEL="${OPENCODE_LOG_LEVEL:-ERROR}"

mkdir -p "$WORKSPACE_DIR" "$CFG_DIR/skills" "$CFG_DIR/plugins" "$OPENCODE_SESSION_ROOT"
chmod 700 "$OPENCODE_SESSION_ROOT"

# 1. Sync latest General Harness from local repo clone if present
if [[ -d "$REPO_DIR/harness" ]]; then
  if [[ -d "$REPO_DIR/.git" && "${ARCNAVE_AUTO_PULL:-0}" == "1" ]]; then
    git -C "$REPO_DIR" pull --ff-only >/dev/null 2>&1 || true
  fi
  cp "$REPO_DIR/harness/config/opencode.muse15.jsonc" "$CFG_DIR/opencode.jsonc"
  cp "$REPO_DIR/harness/config/AGENTS.md" "$CFG_DIR/AGENTS.md"
  rsync -a --delete "$REPO_DIR/harness/skills/" "$CFG_DIR/skills/"
  rsync -a --delete "$REPO_DIR/harness/plugins/" "$CFG_DIR/plugins/"
  find "$CFG_DIR/skills" -type f -name "*.py" -exec chmod +x {} +
  echo "[arcnave-vm] Synced General Harness config, 14 skills, and per-session sandbox plugin into $CFG_DIR."
fi

# 2. Verify Muse Glimmer 1.5 local endpoint on 127.0.0.1:8080
MUSE_HEALTH_URL="${MUSE_BASE_URL%/v1}/health"
if curl -fsS -m 3 "$MUSE_HEALTH_URL" >/dev/null 2>&1; then
  echo "[arcnave-vm] Muse Glimmer 1.5 server is UP ($MUSE_HEALTH_URL)"
else
  echo "[arcnave-vm] WARNING: Muse Glimmer 1.5 is not responding at $MUSE_HEALTH_URL yet."
  echo "             Start deploy/gcloud/start-muse15.sh (or your Muse container) before sending prompts."
fi

# 3. Run preflight verification (set ARCNAVE_SKIP_PREFLIGHT=1 only for debugging)
PREFLIGHT="$REPO_DIR/deploy/scripts/preflight-check.sh"
if [[ "${ARCNAVE_SKIP_PREFLIGHT:-0}" != "1" && -f "$PREFLIGHT" ]]; then
  echo "[arcnave-vm] Running preflight checks..."
  bash "$PREFLIGHT" --allow-offline-model || {
    echo "[arcnave-vm] ERROR: Preflight check failed. Fix the items above before serving users." >&2
    exit 1
  }
fi

# 4. Restart sandboxed ArcNave server on 127.0.0.1:4096 (per-session Bubblewrap isolation)
pkill -f "opencode serve" >/dev/null 2>&1 || true
sleep 1

RUN_SERVER="$REPO_DIR/harness/sandbox/run-server.sh"
if [[ -f "$RUN_SERVER" ]]; then
  echo "[arcnave-vm] Starting ArcNave Sandboxed Server on ${HOST}:${PORT} (workspace: ${WORKSPACE_DIR})..."
  exec bash "$RUN_SERVER" "$WORKSPACE_DIR" --host "$HOST" --port "$PORT"
else
  OPENCODE_BIN="${OPENCODE_BIN:-$HOME/.opencode/bin/opencode}"
  [[ -x "$OPENCODE_BIN" ]] || OPENCODE_BIN="$(command -v opencode)"
  echo "[arcnave-vm] Starting ArcNave Server on ${HOST}:${PORT} (workspace: ${WORKSPACE_DIR})..."
  cd "$WORKSPACE_DIR"
  exec "$OPENCODE_BIN" serve --hostname "$HOST" --port "$PORT"
fi
