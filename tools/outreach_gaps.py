#!/usr/bin/env python3
"""Which councils we read are busiest, and which of them no sales email or named contact has used yet.

Why (chief of staff, 2026-12-25): every weekday the chief of staff picks up to 5 named contacts, best tied to a council
with fresh items that no earlier email has used (a report-first K email reads stale if it repeats a council). Working out
"busy and untouched" took a dozen greps a day across data/excerpts, log.csv, named_contacts.csv and outreach/ready/.
This prints it in one go, busiest first.

  activity = distinct meetings with saved excerpts in the window (per feed), from data/excerpts/<date>/<feed>__<slug>_*.json
  touches  = sales emails in outreach/log.csv about that council (pub-<slug> in personalization_source_url, or c=<slug>
             in the preview link in notes), plus named contacts (outreach/named_contacts.csv municipality) and
             finished emails in outreach/ready/*.md ("· <council>" in a heading)

  python tools/outreach_gaps.py [--days 45] [--feed housing] [--top 25] [--untouched]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
NOT_ONTARIO = {"perry"}  # same list as radar/config.py: pub-perry is Perry, Georgia
FILE = re.compile(r"^(?P<feed>[a-z]+)__(?P<slug>[a-z0-9-]+?)_(?:agenda|postminutes|merged|addendum|postagenda|minutes)", re.I)
PUB = re.compile(r"//([a-z0-9-]+)\.escribemeetings\.com", re.I)  # pub-<slug>, or a custom `host:` subdomain
PREVIEW = re.compile(r"[?&]c=([a-z0-9,-]+)", re.I)
READY = re.compile(r"^##\s.*·\s*(?P<munis>[^·\n]+)$")
NOT_SALES = {"association", "media", "links"}


def council_names(root: Path = ROOT) -> dict[str, str]:
    names: dict[str, str] = {}
    for f in (root / "municipalities.yaml", root / "data" / "discovered.yaml"):
        if f.exists():
            for m in yaml.safe_load(f.read_text()) or []:
                if isinstance(m, dict) and m.get("slug"):
                    names[m["slug"].lower()] = m.get("name", m["slug"])
    return names


def activity(root: Path, since: date, feed: str | None = None) -> dict[str, dict[str, set]]:
    """slug -> feed -> set of (meeting_date, meeting_name)."""
    out: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    base = root / "data" / "excerpts"
    if not base.exists():
        return out
    for day in sorted(base.iterdir()):
        try:
            if date.fromisoformat(day.name) < since:
                continue
        except ValueError:
            continue
        for f in day.glob("*.json"):
            m = FILE.match(f.name)
            if not m or (feed and m["feed"] != feed) or m["slug"].lower() in NOT_ONTARIO:
                continue
            try:
                d = json.loads(f.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            out[m["slug"].lower()][m["feed"]].add((d.get("meeting_date", ""), d.get("meeting_name", "")))
    return out


def page_slug(name: str) -> str:
    """The site's council page slug (preview links use it: c=kawartha-lakes), as radar/tracker.py builds it."""
    try:
        import sys
        sys.path.insert(0, str(ROOT))
        from radar.tracker import council_slug
        return council_slug(name)
    except Exception:  # pragma: no cover - fallback if the package can't be imported
        base = name.split(" of ", 1)[-1] if " of " in name else name
        return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")


def touches(root: Path, names: dict[str, str]) -> dict[str, list[str]]:
    """slug -> list of short labels for who already used that council."""
    by_name = {v.lower(): k for k, v in names.items()}
    by_page = {page_slug(v): k for k, v in names.items()}
    # brief.html preview links use the short form (c=kawartha-lakes, c=st-catharines) as well as the page slug
    by_page.update({re.sub(r"[^a-z0-9]+", "-", (v.split(" of ", 1)[-1] if " of " in v else v).lower()).strip("-"): k
                    for k, v in names.items()})
    out: dict[str, list[str]] = defaultdict(list)
    log = root / "outreach" / "log.csv"
    hosts: dict[str, str] = {}
    for f in (root / "municipalities.yaml", root / "data" / "discovered.yaml"):
        if f.exists():
            for m in yaml.safe_load(f.read_text()) or []:
                if isinstance(m, dict) and m.get("slug") and m.get("host"):
                    hosts[str(m["host"]).lower().removeprefix("https://").split(".", 1)[0]] = m["slug"].lower()
    if log.exists():
        for r in csv.DictReader(log.open()):
            if r.get("stage") != "initial" or (r.get("segment") or "") in NOT_SALES:
                continue
            slugs = {hosts.get(s.lower(), s.lower()[4:] if s.lower().startswith("pub-") else "")
                     for s in PUB.findall(r.get("personalization_source_url") or "")} - {""}
            for grp in PREVIEW.findall(r.get("notes") or ""):
                slugs.update(by_page.get(s.lower(), s.lower()) for s in grp.split(",") if s)
            for s in slugs:
                out[s].append(f"{r['date']} {r.get('template', '')} {r.get('organization', '')}".strip())
    named = root / "outreach" / "named_contacts.csv"
    if named.exists():
        for r in csv.DictReader(named.open()):
            s = by_name.get((r.get("municipality") or "").strip().lower())
            if s:
                out[s].append(f"{r['date']} named {r.get('name', '')} ({r.get('status', '')})")
    for f in sorted((root / "outreach" / "ready").glob("*.md")):
        for line in f.read_text().splitlines():
            m = READY.match(line)
            if not m:
                continue
            for muni in m["munis"].split(","):
                s = by_name.get(muni.strip().lower())
                if s:
                    out[s].append(f"ready {f.stem}")
    return out


def gaps(root: Path = ROOT, today: date | None = None, days: int = 45, feed: str | None = None) -> list[dict]:
    today = today or date.today()
    names = council_names(root)
    act = activity(root, today - timedelta(days=days), feed)
    used = touches(root, names)
    rows = []
    for slug, feeds in act.items():
        meetings = sum(len(v) for v in feeds.values())
        rows.append({
            "slug": slug,
            "council": names.get(slug, slug),
            "meetings": meetings,
            "by_feed": {k: len(v) for k, v in sorted(feeds.items())},
            "touches": used.get(slug, []),
        })
    rows.sort(key=lambda r: (len(r["touches"]) > 0, -r["meetings"], r["council"]))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=45)
    ap.add_argument("--feed", default=None, help="housing, energy or datacentres (default: all)")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--today", default=None)
    ap.add_argument("--untouched", action="store_true", help="only councils no sales email or named contact has used")
    a = ap.parse_args()
    rows = gaps(today=date.fromisoformat(a.today) if a.today else None, days=a.days, feed=a.feed)
    if a.untouched:
        rows = [r for r in rows if not r["touches"]]
    for r in rows[: a.top]:
        feeds = ", ".join(f"{k} {v}" for k, v in r["by_feed"].items())
        used = f"{len(r['touches'])} touch(es): {'; '.join(r['touches'][:3])}" if r["touches"] else "UNTOUCHED"
        print(f"{r['meetings']:>3} meetings  {r['council']:<38} [{feeds}]  {used}")
    print(f"{len(rows)} council(s) with saved excerpts in the last {a.days} days"
          + (" and no touches" if a.untouched else "") + "; untouched first, busiest first.")


if __name__ == "__main__":
    main()
