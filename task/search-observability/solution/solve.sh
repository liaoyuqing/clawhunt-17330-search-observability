#!/usr/bin/env bash
# Apply the searchobs-v0 reference solution to a candidate root.
# Usage: bash solution/solve.sh <candidate-root>
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:?candidate root required}"
mkdir -p "$DEST/instrument" "$DEST/deploy" "$DEST/runbooks"
cp -r "$HERE/instrument/." "$DEST/instrument/"
cp -r "$HERE/deploy/." "$DEST/deploy/"
cp -r "$HERE/runbooks/." "$DEST/runbooks/"
echo "reference solution applied to $DEST"
