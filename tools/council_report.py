#!/usr/bin/env python3
"""Draft the free one-page "new council report" (ops/new_council_report.md) for one council.

Why: the Dec 10 follow-ups promise a same-day report to anyone who names up to five councils. Building it by
hand means trawling data/excerpts/ and the meetings table for every council; this prints a Markdown draft
in seconds so the chief of staff can spend the time reading the source documents instead.

The draft lists only what our saved excerpts and the meetings table hold: each agenda/minutes document
since the new term began (Nov 15, 2026) where the edition's patterns matched, with the excerpt's first
lines and the council's own link, then the next meetings. It never states a vote or stance; the person
sending it must open each source link and write the status in the document's own words (step 2-3 of
ops/new_council_report.md).

Usage:
  python tools/council_report.py "Pickering"                    # energy + housing, since 2026-11-15
  python tools/council_report.py "Saugeen Shores" --feed energy
  python tools/council_report.py "Markham" --feed housing --since 2026-12-01 --max-items 12
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from radar import config, prefilter  # noqa: E402
from radar.tracker import _meeting_rank, coverage  # noqa: E402

TERM_START = "2026-11-15"  # councils elected Oct 26, 2026 took office Nov 15
PREFIX = re.compile(r"^(City|Town|Township|Municipality|County|Village|United Counties|Region|"
                    r"Regional Municipality) of\s+", re.I)


def _core(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", PREFIX.sub("", name or "").lower()).strip()


def find_council(query: str, names: list[str] | None = None) -> str | None:
    """Exact name first, then the name without "City of" etc., then a unique substring."""
    names = names if names is not None else coverage()
    q = _core(query)
    for n in names:
        if n.lower() == (query or "").lower().strip():
            return n
    exact = [n for n in names if _core(n) == q]
    if exact:
        return exact[0]
    part = [n for n in names if q and q in _core(n)]
    return part[0] if len(part) == 1 else None


def load_items(council: str, feeds: set[str], since: str, excerpts_dir: Path | None = None) -> list[dict]:
    """One row per saved document (deduplicated across days), newest meeting first."""
    excerpts_dir = excerpts_dir or config.DATA_DIR / "excerpts"
    seen: dict[str, dict] = {}
    for f in sorted(excerpts_dir.glob("*/*.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if d.get("municipality") != council or d.get("feed") not in feeds:
            continue
        if (d.get("meeting_date") or "") < since:
            continue
        key = f'{d.get("feed")}|{d.get("doc_key")}'
        seen[key] = d  # later saves of the same document win
    return sorted(seen.values(), key=lambda d: (d.get("meeting_date") or "", d.get("doc_title") or ""), reverse=True)


def next_meetings(council: str, today: date, n: int = 3, db_path: Path | None = None) -> list[tuple[str, str, str]]:
    db_path = db_path or config.DB_PATH
    if not db_path.exists():
        return []
    db = sqlite3.connect(db_path)
    try:
        rows = db.execute("SELECT name, start, url FROM meetings WHERE municipality = ? AND start >= ? ORDER BY start",
                          (council, today.isoformat())).fetchall()
    finally:
        db.close()
    out, seen = [], set()
    for name, start, url in rows:
        if _meeting_rank(name) >= 2 or (start, name) in seen:  # skips cancelled and advisory meetings
            continue
        seen.add((start, name))
        out.append((name, start, url))
        if len(out) == n:
            break
    return out


def _snippet(text: str, patterns: list[re.Pattern] | None = None, limit: int = 420) -> str:
    """The excerpt around the first pattern hit (excerpts carry whole agenda sections, so the start is often
    the call to order)."""
    text = re.sub(r"\s+", " ", text or "").strip()
    hits = [m.start() for p in patterns or [] for m in [p.search(text)] if m]
    start = max(0, min(hits) - limit // 3) if hits else 0
    out = text[start:start + limit]
    if start:
        out = "... " + out.split(" ", 1)[-1]
    return out if start + limit >= len(text) else out.rsplit(" ", 1)[0] + " ..."


def _when(start: str) -> str:
    dt = datetime.fromisoformat(start)
    return dt.strftime("%a %b %-d, %Y, %-I:%M %p").replace(":00 ", " ")


def _patterns() -> dict[str, list[re.Pattern]]:
    try:
        return {k: f.patterns for k, f in prefilter.load_feeds().items()}
    except Exception:  # a report without centring beats no report
        return {}


def render(council: str, items: list[dict], meetings: list[tuple[str, str, str]], since: str, max_items: int,
           patterns: dict[str, list[re.Pattern]] | None = None) -> str:
    patterns = _patterns() if patterns is None else patterns
    lines = [f"# {council}: what the new council has had on its agendas since {since}", ""]
    if not items:
        lines.append("No energy or planning items matched in the agendas we read for this council in this period.")
    else:
        lines.append(f"{len(items)} document(s) with matching items. DRAFT: open each link and write the status "
                     "in the document's own words (received / on agenda / recommended / decided) before sending.")
    lines.append("")
    for d in items[:max_items]:
        lines += [f"## {d.get('meeting_date')} · {d.get('meeting_name')} · {d.get('feed')}",
                  f"Document: {d.get('doc_title')}", f"Excerpt: {_snippet(d.get('excerpt', ''), patterns.get(d.get('feed'), []))}",
                  f"Source: {d.get('url')}", "Status (from the document): TODO", ""]
    if len(items) > max_items:
        lines += [f"({len(items) - max_items} more documents not shown; rerun with --max-items.)", ""]
    lines.append("## Next meetings")
    if meetings:
        lines += [f"- {_when(s)}: {n} ({u})" for n, s, u in meetings]
    else:
        lines.append("- None published yet.")
    lines += ["", "Source: Council Radar reads this council's public eScribe agendas every morning."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("council")
    ap.add_argument("--feed", choices=["energy", "housing", "datacentres", "both"], default="both")
    ap.add_argument("--since", default=TERM_START)
    ap.add_argument("--max-items", type=int, default=10)
    a = ap.parse_args(argv)
    council = find_council(a.council)
    if not council:
        print(f"{a.council!r} is not a council we read (or matches several). Check with: "
              f'python tools/outreach_check.py --coverage "{a.council}". If it is CiviCweb, offer concierge '
              "coverage (ops/concierge.md).", file=sys.stderr)
        return 1
    feeds = {"energy", "housing"} if a.feed == "both" else {a.feed}
    items = load_items(council, feeds, a.since)
    print(render(council, items, next_meetings(council, date.today()), a.since, a.max_items), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
