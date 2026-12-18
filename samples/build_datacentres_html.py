"""Render samples/datacentres-sample.md into site/data-centres.html: the Data Centres edition's landing + sample page.

Reuses the housing builder's styles and helpers. Stripe: the existing 'Council Radar: Ontario Energy' links tagged
?client_reference_id=datacentres (no product of its own yet), and the page says so next to the buttons.

The hero's board ("Where the pauses stand") is parsed from the sample's table, so update it there, with its "As of" date.
`radar tracker` rebuilds this page on every deploy, so the meeting count stays current.
"""
import html
import importlib.util
import json
import re
from datetime import date, timedelta
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("build_housing_html", ROOT / "samples" / "build_housing_html.py")
housing = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(housing)

FOUNDING = "https://buy.stripe.com/eVqaEZ3ZGbwjc1Qdm38Vi00?client_reference_id=datacentres"
TEAM = "https://buy.stripe.com/4gM8wRfIo9ob4zobdV8Vi01?client_reference_id=datacentres"
TRIAL = "mailto:councilradaron@gmail.com?subject=Free%20trial%20issue%20-%20Data%20Centres"
# body first, so start.js (which catches mailto:...?subject=) leaves this one as a plain email
PILOT = ("mailto:councilradaron@gmail.com?body=Hi%20Huxley%2C%20please%20send%20me%20details%20of%20the%2060-day%20pilot."
         "&subject=Pilot%20-%20Data%20Centres")
WINDOW_DAYS = 45
BOARD = "Where the pauses stand"
e = html.escape


def board(md: str) -> tuple[str, list[dict]]:
    """("As of" line, rows) from the sample's pause table."""
    block = next((b for b in re.split(r"\n## ", md) if b.startswith(BOARD)), "")
    asof = re.search(r"^\*(As of .+?)\*$", block, flags=re.M)
    rows = []
    for line in block.split("\n"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        link = re.fullmatch(r"\[([^\]]+)\]\((https?://[^)]+)\)", cells[-1])
        if len(cells) == 4 and link:
            rows.append({"who": cells[0], "status": cells[1], "detail": cells[2], "src": link.group(1), "url": link.group(2)})
    return (asof.group(1) if asof else ""), rows


def activity(today: date, excerpts: Path | None = None, days: int = WINDOW_DAYS) -> dict[str, set]:
    """{municipality: {(iso date, meeting name)}}: meetings whose saved excerpts (any edition) match the feed's current
    patterns, so items found before the feed existed count and retired false positives don't."""
    from radar import prefilter
    patterns = prefilter.load_feeds()["datacentres"].patterns
    out: dict[str, set] = {}
    for f in (excerpts or ROOT / "data" / "excerpts").glob("*/*.json"):
        try:
            d = json.loads(f.read_text())
            when = date.fromisoformat((d.get("meeting_date") or "")[:10])
        except (ValueError, OSError):
            continue
        if when < today - timedelta(days=days) or not d.get("municipality"):
            continue
        if any(p.search(d.get("excerpt") or "") for p in patterns):
            out.setdefault(d["municipality"], set()).add((when.isoformat(), (d.get("meeting_name") or "Meeting").strip()))
    return out


def _read_count() -> int:
    try:
        return sum(1 for c in json.loads((ROOT / "site" / "councils.json").read_text())["councils"] if c.get("c")) or 150
    except (OSError, ValueError, KeyError):
        return 150


def hero(md: str, act: dict, read: int) -> str:
    asof, rows = board(md)
    kind = {"Paused": "stop", "Paused, under appeal": "stop", "Rejected": "go"}
    lis = "".join(f'<li><div><b>{e(r["who"])}</b><span class="dc-st {kind.get(r["status"], "wait")}">{e(r["status"])}</span></div>'
                  f'<p>{e(r["detail"])}. <a href="{e(r["url"])}" rel="noopener">{e(r["src"])}</a></p></li>' for r in rows)
    meetings = sum(len(v) for v in act.values())
    proof = (f'In the last {WINDOW_DAYS} days, plus agendas already posted, our filter found data centre items at '
             f'<strong>{meetings} council and committee meetings</strong> in <strong>{len(act)} municipalities</strong>. '
             if meetings else "")
    return f"""
<header class="hs-top"><a class="hs-brand" href="index.html">Council Radar</a>
<nav aria-label="Editions"><a href="index.html">Energy edition</a><a href="housing.html">Housing edition</a><a href="data-centres.html" aria-current="page">Data centres</a></nav>
<a class="hs-cta-sm" href="{TRIAL}" data-start data-edition="datacentres">Start free</a></header>
<section class="hs-hero" aria-labelledby="hs-h1">
<div class="hs-copy">
<h1 id="hs-h1">Know which Ontario councils are opening or closing the door to data centres</h1>
<p class="lede">Council Radar reads the agendas and minutes of {read} Ontario councils every day. The data centres edition pulls out
pauses and interim control by-laws, zoning studies, site applications, and power and water servicing, each linked to the
council's own document.</p>
<p class="hs-btns"><a class="btn" href="{FOUNDING}">Subscribe for $59 a month</a><a class="btn alt" href="{TRIAL}" data-start data-edition="datacentres">Get two free trial issues</a></p>
<p class="also">No card needed for the trial. <a href="{TEAM}">Team plan, $249 a month (5 people)</a>. Cancel any time.
Checkout shows "Council Radar: Ontario Energy"; your order is tagged for this edition.</p>
<p class="also">Law firm or developer? <a href="{PILOT}">Ask about the 60-day pilot</a>: a watchlist, alerts within 24 hours and a named analyst, $990 a month, invoiced.</p>
</div>
<section class="dc-board" aria-labelledby="dc-h"><h2 id="dc-h">{BOARD}</h2><ul>{lis}</ul><p class="dc-asof">{e(asof)}</p></section>
</section>
<section class="hs-proof" aria-label="How much to expect"><p>{proof}This is a narrow edition: some weeks carry one or two items,
and a quiet week's email says so. We don't read Toronto, Burlington,
Sault Ste. Marie or Centre Wellington agendas yet. <a href="guides/data-centre-moratoriums-ontario/">More on the pauses and the appeals</a>.</p></section>
"""


CSS = """
.dc-board{background:#fff;border:1px solid var(--rule);border-radius:12px;padding:1.2rem 1.3rem 1rem}
.dc-board h2{font:700 1.5rem/1.1 "Barlow Semi Condensed","Public Sans",sans-serif;margin:0 0 .4rem;padding:0;border:0}
.dc-board ul{list-style:none;margin:0;padding:0}.dc-board li{border-top:1px solid var(--rule);padding:.65rem 0}
.dc-board li div{display:flex;justify-content:space-between;align-items:center;gap:1rem}
.dc-board b{color:var(--ink)}.dc-board li p{margin:.15rem 0 0;font-size:.92rem;color:var(--muted)}
.dc-st{font-size:.82rem;font-weight:600;border-radius:6px;padding:.15rem .55rem;white-space:nowrap}
.dc-st.stop{background:#F8E3DF;color:#8A2A1B}.dc-st.go{background:#DFF0E5;color:#1F5C39}.dc-st.wait{background:#FBEFD0;color:#6B4A00}
.dc-asof{font-size:.82rem;color:var(--muted);margin:.4rem 0 0}
.hs-proof>p:first-child{margin-bottom:.5rem}
"""


def build(today: date | None = None, out: Path | None = None) -> Path:
    today = today or date.today()
    tpl = (ROOT / "site" / "sample.html").read_text()
    md = (ROOT / "samples" / "datacentres-sample.md").read_text()
    read = _read_count()
    # the hero already shows the pause table, so the issue below starts at the items
    shown = re.sub(rf"\n## {BOARD}\n.*?(?=\n## )", "", md, flags=re.S)
    body = markdown.markdown(shown).replace("<h1>", "<h2>").replace("</h1>", "</h2>")
    head, rest = tpl.split('<body><main><a class="back" href="index.html">Back to Council Radar</a>', 1)
    tail = rest[rest.index("</main>"):]
    title = "Council Radar Data Centres: Ontario council pauses, zoning and sites every Monday"
    desc = f"Data centre pauses, interim control by-laws, zoning studies and site applications from {read} Ontario councils, each linked to its source."
    head = re.sub(r"<title>.*?</title>", f'<title>{title}</title><meta name="description" content="{desc}">', head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*', rf"\g<1>{title}", head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*', rf"\g<1>{desc}", head)
    head = head.replace("sample.html", "data-centres.html").replace("og/sample.png", "og/councils.png")
    head = head.replace("indexOf('data-centres.html')", "indexOf('sample.html')")   # click tracking labels sample views
    head = head.replace("</style>", housing.EXTRA_CSS + CSS + "</style>", 1)
    head = re.sub(r'<link href="https://fonts.googleapis.com/css2\?[^"]*" rel="stylesheet">', housing.FONTS, head, count=1)
    cta = (f'<div class="cta" id="subscribe"><p><strong>Get this every Monday.</strong> Data centre decisions from {read} Ontario '
           f'councils, each item linked to its source. Founding rate for the first 25 subscribers.</p>'
           f'<p><a class="btn" href="{FOUNDING}">Subscribe for $59 a month</a> <a href="{TEAM}">Team plan, $249 a month</a> · '
           f'<a href="{TRIAL}" data-start data-edition="datacentres">Get two free trial issues</a></p></div>')
    tail = tail.replace('<script src="start.js"></script>',
                        '<script>window.CRStart={edition:"datacentres"};</script><script src="start.js"></script>', 1)
    out = out or ROOT / "site" / "data-centres.html"
    out.write_text(head + "<body>" + hero(md, activity(today), read) + "<main>\n" + body + "\n" + cta + tail)
    return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT))
    print(f"wrote {build()}")
