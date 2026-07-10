#!/usr/bin/env bash
set -euo pipefail

MODEL="${MODEL:-qwen2.5-coder:14b}"
ENDPOINT="${ENDPOINT:-http://127.0.0.1:11434/v1}"
OUT="${OUT:-docs/generated/clean_machine_exit_test_latest.json}"
VENV_DIR="${VENV_DIR:-.socra-clean-machine-venv}"
KEEP_WORKDIR="${KEEP_WORKDIR:-0}"
SKIP_APT="${SKIP_APT:-0}"
GUEST_WORKDIR="${GUEST_WORKDIR:-}"

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "This clean-machine bootstrap is intended for an Ubuntu/Linux VM." >&2
  exit 2
fi

if [[ -z "$GUEST_WORKDIR" && "$repo_root" != /tmp/* ]]; then
  guest_root="/tmp/socra-harness-clean-machine"
  rm -rf "$guest_root"
  mkdir -p "$guest_root"
  tar --exclude='.git' --exclude='.socra-clean-machine-venv' -C "$repo_root" -cf - . | tar -C "$guest_root" -xf -
  echo "Copied repo to guest-local writable path: $guest_root"
  exec env GUEST_WORKDIR="$guest_root" "$0" "$@"
fi

if [[ -n "$GUEST_WORKDIR" ]]; then
  cd "$GUEST_WORKDIR"
fi

if command -v lsb_release >/dev/null 2>&1; then
  echo "machine: $(lsb_release -ds)"
else
  echo "machine: $(uname -a)"
fi

prereq_start="$(python3 - <<'PY'
import time
print(time.monotonic())
PY
)"

if [[ "$SKIP_APT" != "1" ]]; then
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y ca-certificates curl git python3 python3-venv python3-pip nodejs npm
  else
    echo "apt-get not found; install git, python3, python3-venv, node, npm, curl, and ca-certificates manually." >&2
    exit 2
  fi
fi

if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh
fi

if ! curl -fsS "${ENDPOINT%/v1}/api/tags" >/dev/null 2>&1; then
  echo "Starting ollama serve in the background..."
  nohup ollama serve > /tmp/socra-ollama-serve.log 2>&1 &
  for _ in $(seq 1 60); do
    if curl -fsS "${ENDPOINT%/v1}/api/tags" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

curl -fsS "${ENDPOINT%/v1}/api/tags" >/dev/null
ollama pull "$MODEL"

prereq_seconds="$(python3 - "$prereq_start" <<'PY'
import sys, time
print(round(time.monotonic() - float(sys.argv[1]), 3))
PY
)"

socra_install_start="$(python3 - <<'PY'
import time
print(time.monotonic())
PY
)"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/python" -m pip install -e .
socra_install_seconds="$(python3 - "$socra_install_start" <<'PY'
import sys, time
print(round(time.monotonic() - float(sys.argv[1]), 3))
PY
)"

notes=(
  --prerequisite-note "Ubuntu/Linux VM clean-machine run."
  --prerequisite-note "Prerequisite setup includes apt packages, Ollama installation if missing, Ollama service start, and model pull."
)

keep_args=()
if [[ "$KEEP_WORKDIR" == "1" ]]; then
  keep_args=(--keep-workdir)
fi

"$VENV_DIR/bin/python" scripts/run_product_five_step_check.py \
  --endpoint "$ENDPOINT" \
  --model "$MODEL" \
  --receipt-scope clean_machine_exit_test \
  --prerequisite-setup-seconds "$prereq_seconds" \
  --socra-install-seconds "$socra_install_seconds" \
  --out "$OUT" \
  "${notes[@]}" \
  "${keep_args[@]}"

echo "clean_machine_exit_test receipt: $OUT"
