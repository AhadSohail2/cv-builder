#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT"
# Respect project .streamlit/config.toml (no usage-stats email prompt in terminal).
ST="${ROOT}/.venv/bin/streamlit"
if [[ -x "$ST" ]]; then
  exec "$ST" run frontend/app.py --browser.gatherUsageStats false
fi
exec streamlit run frontend/app.py --browser.gatherUsageStats false
