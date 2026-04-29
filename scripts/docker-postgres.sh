#!/usr/bin/env bash
# Stop stack from this compose file, then start Postgres.
# Use --reset to remove volumes (fixes stale postgres password / wrong role).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RESET=0
for arg in "$@"; do
  if [[ "$arg" == "--reset" ]]; then RESET=1; fi
done

if [[ "$RESET" == 1 ]]; then
  echo "Removing containers and volumes (all Postgres data for this project is deleted)."
  docker compose down -v --remove-orphans
else
  docker compose down --remove-orphans
fi

docker compose up -d
docker compose ps
echo ""
echo "Postgres is on localhost:5435 -> container :5432 (database: cvbuilder, user: cvbuilder)."
echo "Put this in .env:"
echo "  DATABASE_URL=postgresql+psycopg://cvbuilder:cvbuilder@127.0.0.1:5435/cvbuilder"
