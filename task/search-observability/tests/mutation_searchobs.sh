#!/usr/bin/env bash
# AC3 mutation testing entry point: bash tests/mutation_searchobs.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 "$ROOT/tests/mutation_searchobs.py" --root "$ROOT" "$@"
