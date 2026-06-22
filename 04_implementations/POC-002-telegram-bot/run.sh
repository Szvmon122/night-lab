#!/usr/bin/env bash
# Odpala bota Telegrama (long polling) z venv night-laba.
set -euo pipefail

POC_DIR="$(cd "$(dirname "$0")" && pwd)"
LAB_ROOT="$(cd "$POC_DIR/../.." && pwd)"

source "$LAB_ROOT/.venv/bin/activate"
pip install -q -r "$POC_DIR/requirements.txt"
exec python "$POC_DIR/bot.py"
