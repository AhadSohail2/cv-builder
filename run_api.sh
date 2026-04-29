#!/usr/bin/env bash
# Run from anywhere; switches to project root so `backend` imports work.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT"
PY="${ROOT}/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "No venv at .venv. Run: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi
if ! "$PY" -c "import sqlalchemy" 2>/dev/null; then
  echo "SQLAlchemy not installed. Run: .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi
# `python -m uvicorn` keeps reload workers on the same interpreter as this venv.
exec "$PY" -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
