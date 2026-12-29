#!/usr/bin/env bash
# searchobs-v0 AC2 grading entry: oracle passes, empty submission fails.
# Usage: bash tests/test.sh [--data-dir DIR] [--out-dir DIR]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DATA_DIR=""
OUT_DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --data-dir) DATA_DIR="$2"; shift 2;;
    --out-dir) OUT_DIR="$2"; shift 2;;
    *) echo "unknown arg: $1" >&2; exit 2;;
  esac
done

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ -z "$DATA_DIR" ]; then
  DATA_DIR="$TMP/data"
  python3 environment/seed_searchobs.py --out "$DATA_DIR" > "$TMP/seed.log" 2>&1
fi

echo "== oracle: reference solution over the task tree =="
set +e
python3 tests/grade.py --root "$ROOT" --data-dir "$DATA_DIR" > "$TMP/oracle.log" 2>&1
ORACLE_EXIT=$?
set -e
tail -n 1 "$TMP/oracle.log"
echo "ORACLE_EXIT=$ORACLE_EXIT"

echo "== empty submission: app/ + task.toml only =="
mkdir -p "$TMP/empty"
cp -r "$ROOT/app" "$TMP/empty/app"
cp "$ROOT/task.toml" "$TMP/empty/task.toml"
set +e
python3 tests/grade.py --root "$TMP/empty" --data-dir "$DATA_DIR" > "$TMP/empty.log" 2>&1
EMPTY_EXIT=$?
set -e
tail -n 1 "$TMP/empty.log"
echo "EMPTY_EXIT=$EMPTY_EXIT"

if [ -n "$OUT_DIR" ]; then
  mkdir -p "$OUT_DIR"
  cp "$TMP/oracle.log" "$OUT_DIR/ac2-oracle.txt"
  cp "$TMP/empty.log" "$OUT_DIR/ac2-empty.txt"
fi

if [ "$ORACLE_EXIT" -eq 0 ] && [ "$EMPTY_EXIT" -ne 0 ]; then
  echo "TEST OK oracle_exit=$ORACLE_EXIT empty_exit=$EMPTY_EXIT"
  exit 0
fi
echo "TEST FAILED oracle_exit=$ORACLE_EXIT empty_exit=$EMPTY_EXIT" >&2
exit 1
