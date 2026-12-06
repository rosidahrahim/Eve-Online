#!/usr/bin/env python3
"""Record a new version of a page:  python3 _tools/bump.py <slug> <version> "<what changed>" [YYYY-MM-DD]
Then edit the page if you have not yet, and run  python3 _tools/build.py"""
import json, sys, datetime
from pathlib import Path
f = Path(__file__).resolve().parent / "versions.json"
V = json.loads(f.read_text(encoding="utf-8"))
if len(sys.argv) < 4:
    sys.exit(__doc__)
slug, ver, change = sys.argv[1:4]
date = sys.argv[4] if len(sys.argv) > 4 else datetime.date.today().isoformat()
p = next(x for x in V["pages"] if x["slug"] == slug)
p["version"], p["date"] = ver, date
p["history"].insert(0, {"version": ver, "date": date, "change": change})
f.write_text(json.dumps(V, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"{slug} -> v{ver} ({date})")
