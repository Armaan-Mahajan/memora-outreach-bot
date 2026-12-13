#!/usr/bin/env bash
# Copy the learning bot's kit (memora-teaching-bot reels/remotion/src/kit + its fonts and ground texture) into src/teach/.
# The copy is never edited here: change it in memora-teaching-bot, then run this. tools/test_teach_sync.py checks the copy.
# Usage: bash tools/sync_teach.sh [path to memora-teaching-bot]   (default: beside this repo)
set -euo pipefail
RM="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TB="${1:-$RM/../../../memora-teaching-bot}"; SRC="$TB/reels/remotion"
[ -d "$SRC/src/kit" ] || { echo "no learning-bot kit at $SRC/src/kit"; exit 1; }
rm -rf "$RM/src/teach"; mkdir -p "$RM/src/teach"; cp "$SRC"/src/kit/* "$RM/src/teach/"
for a in ground.jpg newsreader.woff2 newsreader-italic.woff2 newsreader-OFL.txt; do cp "$SRC/public/$a" "$RM/public/$a"; done
echo "src/teach ← $(git -C "$TB" rev-parse --short HEAD 2>/dev/null || echo '?') ($(ls "$RM/src/teach" | wc -l) files)"
