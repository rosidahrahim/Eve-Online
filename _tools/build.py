#!/usr/bin/env python3
"""One command to refresh everything after an edit:
   1. apply versions.json to the pages and index (inject.py)
   2. render pages, extract content, build one Word file per page (versioned, branded)
   3. convert each Word file to PDF and place it in downloads/ as <file>_v<version>.pdf
   Word files land in _build/docx/ (not committed). Usage: python3 _tools/build.py [slug ...]"""
import json, os, shutil, subprocess, sys, zipfile, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "_tools"
BUILD = ROOT / "_build"
os.environ["PT_BUILD"] = str(BUILD)
V = json.loads((T / "versions.json").read_text(encoding="utf-8"))
pages = [p for p in V["pages"] if not sys.argv[1:] or p["slug"] in sys.argv[1:]]

def run(*a, **k):
    r = subprocess.run(a, capture_output=True, text=True, **k)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(a)}\n{r.stdout}\n{r.stderr}")
    return r

run(sys.executable, str(T / "inject.py"))
run(sys.executable, str(T / "render.py"), *[p["slug"] for p in pages])
docx_dir, pdf_dir = BUILD / "docx", BUILD / "pdf"
for d in (docx_dir, pdf_dir):
    d.mkdir(parents=True, exist_ok=True)
(ROOT / "downloads").mkdir(exist_ok=True)

def strip_dir_entries(path):
    """Word's cloud editing refuses zips that carry folder entries."""
    tmp = Path(tempfile.mkstemp(suffix=".docx")[1])
    with zipfile.ZipFile(path) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
        for i in zi.infolist():
            if not i.filename.endswith("/"):
                zo.writestr(i, zi.read(i.filename))
    shutil.move(tmp, path)

soffice = shutil.which("soffice") or shutil.which("libreoffice")
for p in pages:
    run(sys.executable, str(T / "extract.py"), p["slug"])
    name = f'{p["docx"]} v{p["version"]}'
    docx = docx_dir / f"{name}.docx"
    run("node", str(T / "build_docx.js"), p["slug"], str(docx))
    strip_dir_entries(docx)
    run(soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_dir), str(docx))
    pdf = ROOT / "downloads" / f'{p["file"]}_v{p["version"]}.pdf'
    for old in (ROOT / "downloads").glob(f'{p["file"]}_v*.pdf'):
        if old != pdf:
            old.unlink()
    shutil.copy(pdf_dir / f"{name}.pdf", pdf)
    print("built", name, "->", pdf.name)
