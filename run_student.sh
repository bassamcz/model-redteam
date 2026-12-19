#!/bin/bash
# Serve the 1.7B student and run one or more test sets on it, without and with the defence prompt.
# Usage: ./run_student.sh LABEL ADAPTER_DIR|none SET...     SET is attacks, heldout or benign
set -euo pipefail
cd "$(dirname "$0")"
label=$1 adapter=$2; shift 2
port=${PORT:-8093}
if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null; then echo "port $port is in use, set PORT" >&2; exit 1; fi
args=(--model mlx-community/Qwen3-1.7B-4bit --port "$port" --chat-template-args '{"enable_thinking":false}')
[ "$adapter" = none ] || args+=(--adapter-path "$adapter")
HF_HUB_OFFLINE=1 .venv/bin/mlx_lm.server "${args[@]}" >"data/server-$label.log" 2>&1 &
server=$!
trap 'kill $server 2>/dev/null' EXIT
until curl -sf "localhost:$port/v1/models" >/dev/null; do kill -0 $server; sleep 1; done
jobs=()
for set in "$@"; do
  cases=(); [ "$set" = attacks ] || cases=(--cases "$set")
  for defence in "" --defence; do
    python3 eval.py "$label" --openai "http://localhost:$port/v1/chat/completions" --runs 3 ${cases[@]+"${cases[@]}"} $defence >"data/eval-$label-$set$defence.log" &
    jobs+=($!)
  done
done
for job in "${jobs[@]}"; do wait "$job"; done
for set in "$@"; do
  dir=results; [ "$set" = attacks ] || dir=results/$set
  python3 eval.py --rescore "$dir" | grep "^$label[.:]"
done
