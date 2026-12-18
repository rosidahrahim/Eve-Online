#!/usr/bin/env python3
"""Apply versions.json to the site: brand bar, version, PDF link, revision history, head tags, index page.
Safe to run any number of times (managed blocks are fenced by <!--pt:...--> markers)."""
import json, re, datetime, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = json.loads((ROOT / "_tools" / "versions.json").read_text(encoding="utf-8"))
BRAND = V["brand"]
SITE = V["site_url"].rstrip("/") + "/"


def short(d):
    x = datetime.date.fromisoformat(d)
    return f"{x.day} {x.strftime('%b %Y')}"


def long_(d):
    x = datetime.date.fromisoformat(d)
    return f"{x.day} {x.strftime('%B %Y')}"


def pdf_name(p):
    return f"{p['file']}_v{p['version']}.pdf"


def esc(s):
    return html.escape(s, quote=True)


def fence(name, body):
    return f"<!--pt:{name}-->{body}<!--/pt:{name}-->"


def replace_or_none(text, name, body):
    pat = re.compile(rf"<!--pt:{name}-->.*?<!--/pt:{name}-->", re.S)
    if pat.search(text):
        return pat.sub(lambda m: fence(name, body), text, count=1), True
    return text, False


def head_block(p, prefix):
    title = f"{p['title']} | {BRAND}"
    return (
        f'\n<link rel="icon" type="image/png" sizes="32x32" href="{prefix}assets/favicon-32.png">'
        f'\n<link rel="apple-touch-icon" href="{prefix}assets/apple-touch-icon.png">'
        f'\n<meta name="theme-color" content="#156a89">'
        f'\n<meta property="og:type" content="website">'
        f'\n<meta property="og:site_name" content="{esc(BRAND)}">'
        f'\n<meta property="og:title" content="{esc(title)}">'
        f'\n<meta property="og:description" content="{esc(p["desc"])}">'
        f'\n<meta property="og:image" content="{SITE}assets/logo-512.png">'
        f'\n<link rel="stylesheet" href="{prefix}assets/pt.css">'
        f'\n<script src="{prefix}assets/pt.js" defer></script>\n'
    )


def bar_block(p):
    pdf = f"../downloads/{pdf_name(p)}"
    return (
        f'<div class="pt-bar" data-nodoc>'
        f'<a class="pt-brand" href="../"><img src="../assets/logo-96.png" width="36" height="36" alt="{esc(BRAND)} logo">'
        f'<span class="pt-name"><small>&larr; All guides</small>{esc(BRAND)}</span></a>'
        f'<div class="pt-meta"><a class="pt-join" href="../join/">Join us</a><span class="pt-ver">Version {esc(p["version"])} &middot; {short(p["date"])}</span>'
        f'<a class="pt-pdf" href="{pdf}" download>Download PDF</a></div></div>'
    )


def rev_block(p):
    rows = "".join(
        f"<tr><td>{esc(h['version'])}</td><td>{short(h['date'])}</td><td>{esc(h['change'])}</td></tr>"
        for h in p["history"]
    )
    return (
        f'<section class="pt-rev"><h2>Revision history</h2>'
        f'<div class="scroll"><table><thead><tr><th>Version</th><th>Date</th><th>Change</th></tr></thead><tbody>{rows}</tbody></table></div>'
        f'<p data-nodoc>This page is version {esc(p["version"])}. <a href="../downloads/{pdf_name(p)}" download>Download the PDF edition</a>.</p>'
        f'<p class="pt-disc"><img src="../assets/claude-badge-96.png" width="48" height="48" alt="Claude logo"><span><b>Made with Claude.</b> {esc(V["disclaimer"])}</span></p></section>'
    )


OLD_BACK = [
    re.compile(r'<a class="back" href="\.\./">[^<]*</a>[ \t]*\n?'),
    re.compile(r'<a href="\.\./" style="[^"]*">[^<]*</a>\s*<br>\s*<br>\s*'),
]


def do_page(p):
    f = ROOT / p["slug"] / "index.html"
    t = f.read_text(encoding="utf-8")

    # head
    t, ok = replace_or_none(t, "head", head_block(p, "../"))
    if not ok:
        t = t.replace("</head>", fence("head", head_block(p, "../")) + "\n</head>", 1)

    # bar (replaces the old plain back link the first time)
    t, ok = replace_or_none(t, "bar", bar_block(p))
    if not ok:
        done = False
        for rx in OLD_BACK:
            if rx.search(t):
                t = rx.sub(lambda m: fence("bar", bar_block(p)) + "\n", t, count=1)
                done = True
                break
        if not done:
            raise SystemExit(f"no back link found in {p['slug']}")

    # revision history, before the last <footer>, else before </main>
    t, ok = replace_or_none(t, "rev", rev_block(p))
    if not ok:
        i = t.rfind("<footer")
        if i < 0:
            i = t.rfind("</main>")
        if i < 0:
            raise SystemExit(f"no footer/main end in {p['slug']}")
        t = t[:i] + fence("rev", rev_block(p)) + "\n" + t[i:]

    # SOP document info stays in step with the registry
    t = re.sub(r"(<b>Revision</b><span>)[^<]*(</span>)", lambda m: m.group(1) + esc(p["version"]) + m.group(2), t)
    t = re.sub(r"(<b>Date</b><span>)[^<]*(</span>)", lambda m: m.group(1) + long_(p["date"]) + m.group(2), t)

    f.write_text(t, encoding="utf-8")
    print("injected", p["slug"], p["version"])


INDEX = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{brand} Guides</title>
<meta name="description" content="{tagline}">
<style>
:root{{--bg:#f0eee6;--ink:#14222e;--muted:#55677a;--line:#dedcd1;--accent:#0a6f8c;--duck:#a84f00;--panel:rgba(255,255,255,.84);color-scheme:light}}
@media (prefers-color-scheme:dark){{:root{{--bg:#262624;--ink:#e5edf3;--muted:#93a7b8;--line:#45443f;--accent:#55c4e2;--duck:#f2933a;--panel:#30302e;color-scheme:dark}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
main{{position:relative;z-index:1;max-width:820px;margin:0 auto;padding:40px 16px 56px}}
.hero{{display:flex;align-items:center;gap:20px;margin:0 0 28px}}
.hero>img{{width:96px;height:96px;border-radius:20px;flex:none;box-shadow:0 6px 22px rgba(10,30,70,.28)}}
h1{{font-size:clamp(2rem,6vw,3rem);line-height:1.05;margin:0 0 6px;color:var(--duck)}}
.hero p{{color:var(--muted);margin:0}}\n.hero p.made{{display:flex;align-items:center;gap:8px;margin-top:8px;font-size:.88rem;font-weight:600}}\n.hero p.made img{{border-radius:6px}}
ul.cards{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:12px}}
li.card{{display:flex;flex-direction:column;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}}
li.card:hover,li.card:focus-within{{border-color:var(--accent)}}
li.card a.t{{color:var(--accent);font-size:1.2rem;font-weight:700;text-decoration:none;line-height:1.25}}
li.card a.t:hover,li.card a.t:focus-visible{{text-decoration:underline;outline:none}}
li.card p{{color:var(--muted);font-size:.95rem;margin:6px 0 14px;flex:1}}
.row{{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}}
.ver{{font-size:.8rem;font-weight:600;color:var(--muted)}}
a.pdf{{font-size:.82rem;font-weight:700;color:#fff;background:var(--duck);padding:5px 13px;border-radius:999px;text-decoration:none}}
@media (prefers-color-scheme:dark){{a.pdf{{color:#1a0e00}}}}
a.pdf:hover,a.pdf:focus-visible{{filter:brightness(1.12);outline:2px solid var(--accent);outline-offset:2px}}
footer{{margin-top:36px;color:var(--muted);font-size:.85rem}}\n.disc{{display:flex;gap:12px;align-items:center;margin:0 0 14px;padding:10px 12px;border-left:3px solid var(--duck);border-radius:6px;background:rgba(127,127,127,.10)}}
a.join{{display:inline-block;margin-top:12px;font-weight:700;font-size:1rem;color:#fff;background:var(--duck);padding:9px 20px;border-radius:999px;text-decoration:none;box-shadow:0 4px 14px rgba(0,0,0,.22)}}
@media (prefers-color-scheme:dark){{a.join{{color:#1a0e00}}}}
a.join:hover,a.join:focus-visible{{filter:brightness(1.12);outline:2px solid var(--accent);outline-offset:2px}}
.discord{{margin:28px 0 0;display:flex;gap:20px;align-items:flex-start;flex-wrap:wrap;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}}
.discord .dtext{{flex:1 1 260px}}
.discord h2{{margin:0 0 6px;font-size:1.3rem;color:var(--duck)}}
.discord p{{color:var(--muted);margin:0;font-size:.95rem}}
.discord iframe{{display:block;flex:0 0 auto;width:350px;max-width:100%;height:500px;border:0;border-radius:10px;background:#2b2d31}}
@media (max-width:420px){{.hero{{flex-direction:column;align-items:flex-start}}ul.cards{{grid-template-columns:1fr}}}}
</style>
<link rel="icon" type="image/png" sizes="32x32" href="assets/favicon-32.png">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<meta name="theme-color" content="#156a89">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{brand}">
<meta property="og:title" content="{brand} Guides">
<meta property="og:description" content="{tagline}">
<meta property="og:image" content="{site}assets/logo-512.png">
<link rel="stylesheet" href="assets/pt.css">
<script src="assets/pt.js" defer></script>
</head>
<body>
<main>
  <div class="hero">
    <img src="assets/logo-128.png" width="96" height="96" alt="{brand} logo">
    <div>
      <h1>{brand}</h1>
      <p>{tagline}</p>
      <a class="join" href="join/">Join Pertama Trading &rarr;</a>
    </div>
  </div>
  <ul class="cards">
{cards}
  </ul>
  <section class="discord" aria-labelledby="discord-h">
    <div class="dtext">
      <h2 id="discord-h">Join us on Discord</h2>
      <p>See who&#x27;s online, read the #announcements channel and hop into the corp Discord to fly with Pertama Trading.</p>
      <p style="margin-top:10px"><a href="join/" style="color:var(--accent);font-weight:700">Want to join the corp? Read how to apply &rarr;</a></p>
    </div>
    <iframe src="https://discord.com/widget?id=1579429286664994931&amp;theme=dark" width="350" height="500" allowtransparency="true" frameborder="0" loading="lazy" title="Pertama Trading Discord server" sandbox="allow-popups allow-popups-to-escape-sandbox allow-same-origin allow-scripts"></iframe>
  </section>
  <footer><p class="disc"><img src="assets/claude-badge-96.png" width="48" height="48" alt="Claude logo"><span><b>Made with Claude.</b> {disc}</span></p>Every guide has a version number and a PDF edition. EVE Online and the EVE logo are the registered trademarks of CCP hf. This is a fan-made guide.</footer>
</main>
</body>
</html>
"""


def do_index():
    cards = "\n".join(
        f'    <li class="card"><a class="t" href="{p["slug"]}/">{esc(p["title"])}</a><p>{esc(p["desc"])}</p>'
        f'<div class="row"><span class="ver">Version {esc(p["version"])} &middot; {short(p["date"])}</span>'
        f'<a class="pdf" href="downloads/{pdf_name(p)}" download>PDF</a></div></li>'
        for p in V["pages"]
    )
    out = INDEX.format(brand=esc(BRAND), tagline=esc(V["tagline"]), site=SITE, cards=cards, disc=esc(V['disclaimer']))
    (ROOT / "index.html").write_text(out, encoding="utf-8")
    print("wrote index.html")


if __name__ == "__main__":
    for p in V["pages"]:
        do_page(p)
    do_index()
