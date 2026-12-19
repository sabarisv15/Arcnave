#!/usr/bin/env bash
# Official vLLM Serving Script for Google Gemma 4 31B IT
#
# Based on official vLLM Gemma 4 Usage Guide:
#   https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html
#   https://github.com/vllm-project/vllm/pull/39027
#
# Matches OpenCode V2 config/opencode.jsonc:
#   - Auto tool-calling (--tool-call-parser gemma4)
#   - Native reasoning/thinking extraction (--reasoning-parser gemma4 + enable_thinking: true)
#   - Prefix caching + chunked prefill + async scheduling for low multi-turn latency
#   - Prompt token cache details for observability (--enable-prompt-tokens-details)
#   - Native API key authentication (--api-key)
#
# Presets via environment variables:
#   Single 96GB GPU (RTX PRO 6000 / H100):  TP_SIZE=1 MAX_MODEL_LEN=131072 (defaults)
#   Dual 80-96GB GPUs (2x H100 / A100):     TP_SIZE=2 MAX_MODEL_LEN=262144
#
# Required:
#   VLLM_API_KEY   Secret API key that OpenCode sends in Authorization: Bearer <key>
set -euo pipefail

MODEL_PATH="${MODEL_PATH:-google/gemma-4-31B-it}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
TP_SIZE="${TP_SIZE:-1}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-131072}"
GPU_MEM_UTIL="${GPU_MEM_UTIL:-0.92}"
VLLM_API_KEY="${VLLM_API_KEY:-}"

if [[ -z "$VLLM_API_KEY" ]]; then
  echo "ERROR: Set VLLM_API_KEY before starting vLLM (e.g. export VLLM_API_KEY=\$(openssl rand -hex 24))" >&2
  exit 1
fi

EXTRA_ARGS=()
if [[ -n "${CHAT_TEMPLATE:-}" && -f "${CHAT_TEMPLATE}" ]]; then
  EXTRA_ARGS+=(--chat-template "$CHAT_TEMPLATE")
fi

exec vllm serve "$MODEL_PATH" \
  --host "$HOST" \
  --port "$PORT" \
  --api-key "$VLLM_API_KEY" \
  --tensor-parallel-size "$TP_SIZE" \
  --gpu-memory-utilization "$GPU_MEM_UTIL" \
  --max-model-len "$MAX_MODEL_LEN" \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --async-scheduling \
  --enable-prompt-tokens-details \
  --enable-auto-tool-choice \
  --tool-call-parser gemma4 \
  --reasoning-parser gemma4 \
  --default-chat-template-kwargs '{"enable_thinking": true}' \
  --limit-mm-per-prompt '{"image": 10, "audio": 0}' \
  --mm-processor-kwargs '{"max_soft_tokens": 1120}' \
  "${EXTRA_ARGS[@]}"
