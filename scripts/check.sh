#!/usr/bin/env bash
# Local and CI entry point. Exits non-zero if any check fails.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(pwd)
python3 scripts/test_align.py
python3 scripts/checks/dead_code.py "$root"
# Byte-order sort: en_US collation puts 2026-11-21b.txt before 2026-11-21.txt.
LC_ALL=C bash scripts/checks/jn_regen.sh "$root"
python3 scripts/checks/jn_assets.py "$root"
