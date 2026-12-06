# Pertama Trading site tools

Every guide page has a version number, a revision history and a PDF edition. `versions.json` is the single source of truth.

## Updating a guide
1. Edit the page, e.g. `sop/index.html`.
2. Record the new version: `python3 _tools/bump.py sop 1.5 "What changed"` (adds a revision-history row, sets the date to today).
3. Rebuild: `python3 _tools/build.py` (or `python3 _tools/build.py sop`).

The build refreshes the version bar, revision history and index cards on the site, then makes the Word file and the PDF.
- PDF: `downloads/<file>_v<version>.pdf` (committed, replaces the older version of the same guide)
- Word: `_build/docx/<name> v<version>.docx` (not committed, hand it to the owner for iCloud)

Numbering: bump the minor number (1.4 to 1.5) for corrections and small changes, the major number (1.x to 2.0) when the procedure itself changes.

## Needs
python3 with beautifulsoup4 and playwright (chromium), node with the `docx` package, LibreOffice (`soffice`).
Page-specific clean-up rules for the Word/PDF edition live in `build_docx.js` (gas, plex-math).
