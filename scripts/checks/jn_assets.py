#!/usr/bin/env python3
"""Proposed japanese-note check: version.txt/index.html must match the hash of css/style.css + js/app.js."""
import hashlib, re, sys
from pathlib import Path
root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
vp = root / "version.txt"
if not vp.exists(): print("no version.txt (pre-#15)"); sys.exit(0)
lines = vp.read_text().splitlines()
d = hashlib.sha256()
for p in (root/"css"/"style.css", root/"js"/"app.js"):
    d.update(p.name.encode()); d.update(b"\0"); d.update(p.read_bytes())
h = d.hexdigest()[:12]
html = (root/"index.html").read_text()
css = re.search(r"css/style\.css\?v=([0-9]+)", html).group(1)
cur = re.search(r'var current = "([0-9]+)"', html).group(1)
errs = []
if len(lines) < 2 or lines[1].strip() != h: errs.append(f"version.txt hash {lines[1:2]} != assets {h}: run `python3 scripts/add_note.py --sync-assets`")
if not (lines[0] == css == cur): errs.append(f"version mismatch txt={lines[0]} css={css} current={cur}: run --sync-assets")
print("\n".join(errs) or "ok"); sys.exit(1 if errs else 0)
