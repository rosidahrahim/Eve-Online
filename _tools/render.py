#!/usr/bin/env python3
"""Render every page in headless Chromium (so script-built tables exist) and save the final HTML."""
import asyncio, json, os, sys
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
BUILD = Path(os.environ["PT_BUILD"])
slugs = [p["slug"] for p in json.loads((ROOT / "_tools/versions.json").read_text())["pages"]]
only = sys.argv[1:] or slugs
(BUILD / "rendered").mkdir(parents=True, exist_ok=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page()
        for s in only:
            await pg.goto(f"file://{ROOT}/{s}/index.html")
            await pg.wait_for_timeout(500)
            (BUILD / "rendered" / f"{s}.html").write_text(await pg.content(), encoding="utf-8")
        await b.close()

asyncio.run(main())
