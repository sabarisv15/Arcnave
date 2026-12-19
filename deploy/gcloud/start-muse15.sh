#!/usr/bin/env bash
# Private Loopback Launcher for Meta Muse Glimmer 1.5 30B (Q8_0 + Vision + optional DFlash-2)
# Official Meta deployment docs: https://dev.meta.ai/docs/muse-glimmer/deploy
set -euo pipefail

[[ -f /etc/arcnave/arcnave.env ]] && set -a && source /etc/arcnave/arcnave.env && set +a

LLAMA_BIN="${LLAMA_SERVER_BIN:-/opt/arcnave/llama.cpp/build/bin/llama-server}"
MODEL_DIR="${MUSE_MODEL_DIR:-/opt/arcnave/models}"

MAIN_MODEL="${MUSE_MAIN_GGUF:-$(ls "$MODEL_DIR"/*Muse-Glimmer-1.5*Q8_0*.gguf 2>/dev/null | head -n 1 || true)}"
MMPROJ_MODEL="${MUSE_MMPROJ_GGUF:-$(ls "$MODEL_DIR"/*mmproj*.gguf 2>/dev/null | head -n 1 || true)}"
DRAFT_MODEL="${MUSE_DRAFT_GGUF:-$(ls "$MODEL_DIR"/*DFlash*.gguf 2>/dev/null | head -n 1 || true)}"

if [[ ! -x "$LLAMA_BIN" ]]; then
  echo "ERROR: llama-server not found at $LLAMA_BIN" >&2
  exit 1
fi
if [[ -z "$MAIN_MODEL" || ! -f "$MAIN_MODEL" ]]; then
  echo "ERROR: Muse Glimmer 1.5 Q8_0 GGUF not found in $MODEL_DIR" >&2
  exit 1
fi

ARGS=(
  -m "$MAIN_MODEL"
  --alias "muse-glimmer-1.5"
  --host 127.0.0.1
  --port 8080
  --ctx-size 131072
  --jinja
  -fa on
  --metrics
  --api-key "${MUSE_API_KEY:-arcnave-local}"
)

if [[ -n "$MMPROJ_MODEL" && -f "$MMPROJ_MODEL" ]]; then
  ARGS+=(--mmproj "$MMPROJ_MODEL")
fi
if [[ -n "$DRAFT_MODEL" && -f "$DRAFT_MODEL" ]]; then
  ARGS+=(--model-draft "$DRAFT_MODEL")
fi

echo "[arcnave-llama] Starting Muse Glimmer 1.5 on 127.0.0.1:8080"
exec "$LLAMA_BIN" "${ARGS[@]}"
