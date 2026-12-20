#!/usr/bin/env bash
# Private Loopback Launcher for Meta Muse Glimmer 1.5 30B (Q8_0 + Vision + DFlash-2)
# Verified baseline flags matching benchmarked production configuration:
#   reasoning_effort=medium, temp=1.0, top_p=0.95, top_k=64, ctx=1048576 (1M native), image-max-tokens=4096
set -euo pipefail

[[ -f /etc/arcnave/arcnave.env ]] && set -a && source /etc/arcnave/arcnave.env && set +a

LLAMA_BIN="${LLAMA_SERVER_BIN:-/opt/arcnave/llama.cpp/build/bin/llama-server}"
MODEL_DIR="${MUSE_MODEL_DIR:-/opt/arcnave/models}"
HOST="${MUSE_HOST:-127.0.0.1}"
PORT="${MUSE_PORT:-8080}"
CTX_SIZE="${MUSE_CTX_SIZE:-1048576}"

if [[ ! -x "$LLAMA_BIN" ]]; then
  echo "ERROR: llama-server not found or not executable at $LLAMA_BIN" >&2
  exit 1
fi

find_gguf() {
  local pattern="$1"
  find "$MODEL_DIR" -maxdepth 2 -type f -iname "$pattern" 2>/dev/null | sort | head -n 1 || true
}

MAIN_MODEL="${MUSE_MAIN_GGUF:-$(find_gguf '*Muse-Glimmer-1.5*Q8_0*.gguf')}"
MMPROJ_MODEL="${MUSE_MMPROJ_GGUF:-$(find_gguf '*mmproj*.gguf')}"
DRAFT_MODEL="${MUSE_DRAFT_GGUF:-$(find_gguf '*dflash*.gguf')}"

if [[ -z "$MAIN_MODEL" || ! -f "$MAIN_MODEL" ]]; then
  echo "ERROR: Muse Glimmer 1.5 Q8_0 GGUF not found in $MODEL_DIR" >&2
  exit 1
fi

if [[ "$MAIN_MODEL" == /dev/shm/* ]]; then
  echo "[arcnave-llama] WARNING: Model is in /dev/shm (RAM disk) and will be lost on VM stop/reboot. Move to persistent disk (/opt/arcnave/models/)." >&2
fi

ARGS=(
  -m "$MAIN_MODEL"
  -ngl 999
  -fa on
  --jinja
  --chat-template-kwargs '{"reasoning_effort":"medium"}'
  -c "$CTX_SIZE"
  -np 1
  --temp 1.0
  --top-p 0.95
  --top-k 64
  -a "muse-glimmer-1.5"
  --host "$HOST"
  --port "$PORT"
  --metrics
)

if [[ -n "${MUSE_API_KEY:-}" ]]; then
  ARGS+=(--api-key "$MUSE_API_KEY")
fi

if [[ -n "$MMPROJ_MODEL" && -f "$MMPROJ_MODEL" ]]; then
  ARGS+=(--mmproj "$MMPROJ_MODEL" --image-max-tokens 4096)
else
  echo "[arcnave-llama] WARNING: mmproj vision GGUF not found in $MODEL_DIR — image/scan vision disabled." >&2
fi

if [[ -n "$DRAFT_MODEL" && -f "$DRAFT_MODEL" ]]; then
  ARGS+=(-md "$DRAFT_MODEL" --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999)
else
  echo "[arcnave-llama] NOTE: DFlash-2 draft GGUF not found in $MODEL_DIR — running without speculative decoding." >&2
fi

echo "[arcnave-llama] Starting Muse Glimmer 1.5 on ${HOST}:${PORT}"
echo "[arcnave-llama] Main   : $MAIN_MODEL"
[[ -n "$MMPROJ_MODEL" ]] && echo "[arcnave-llama] Vision : $MMPROJ_MODEL"
[[ -n "$DRAFT_MODEL" ]] && echo "[arcnave-llama] Draft  : $DRAFT_MODEL"
exec "$LLAMA_BIN" "${ARGS[@]}"
