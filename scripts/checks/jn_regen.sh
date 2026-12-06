#!/bin/bash
# Proposed check for japanese-note: notes/*.json must equal what scripts/add_note.py produces from examples/*.txt
# usage: jn_regen.sh <repo-dir-at-some-commit>
set -u
src=$(realpath "$1"); tmp=$(mktemp -d); cp -r "$src" "$tmp/r"; cd "$tmp/r"
rm -f notes/2026-*.json; echo '[]' > notes/index.json
for f in $(ls examples/*.txt | sort); do python3 scripts/add_note.py "$f" >/dev/null 2>"$tmp/err" || { echo "FAIL $f"; cat "$tmp/err"; }; done
rc=0
for f in $(cd "$src" && ls notes/*.json); do
  if ! diff -q "$src/$f" "$tmp/r/$f" >/dev/null; then echo "DRIFT $f (hand-edited or stale; regenerate via scripts/add_note.py examples/<date>.txt)"; rc=1; fi
done
for f in $(cd "$tmp/r" && ls notes/*.json); do [ -e "$src/$f" ] || { echo "MISSING $f"; rc=1; }; done
exit $rc
