#!/usr/bin/env python3
"""Who is due their one follow-up, oldest first, with the council to pull a fresh item from.

Why (chief of staff, 2026-12-22): sending pauses Dec 23 to Jan 3, and from Jan 4 about 40 people emailed since Dec 10 become
due their single follow-up at once. Working that out by hand from log.csv (who replied, who bounced, who already had a
follow-up, which council each email was about, two people at one firm) is slow and easy to get wrong. This prints the queue.

Rules it applies (ops/outreach_task.md):
- one follow-up per person, ever: skips anyone with a follow-up or reply row, or status replied / bounced;
- never contacts suppression.csv (email or domain);
- 7+ days after the first email, and not before --not-before (holiday pacing: 2027-01-04);
- not before a date written in the first email's notes as "follow-up no earlier than YYYY-MM-DD" (an auto-reply said they're away);
- one person per organization per run: a later colleague at the same firm is marked "next run";
- only people first emailed since the Dec 10 reset (--first-since); earlier rows without a follow-up were held on purpose;
- link-building pitches and association/media emails are not sales follow-ups and are left out.

The council comes from the first email's personalization_source_url (pub-<slug>.escribemeetings.com), so the follow-up can
carry one new item from that council since the first email: `python tools/council_report.py "<council>" --since <date>`.

  python tools/followups_due.py [--today 2027-01-04] [--not-before 2027-01-04]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "outreach" / "log.csv"
SUPPRESSION = ROOT / "outreach" / "suppression.csv"
NOT_SALES_SEGMENTS = {"association", "media", "links"}
SLUG = re.compile(r"//([a-z0-9-]+)\.escribemeetings\.com", re.I)  # pub-<slug>, or a custom host (municipalities.yaml `host:`)
MEETING_ID = re.compile(r"[?&]Id=([0-9a-f-]{36})", re.I)
# Set in log.csv notes when an auto-reply says the person is away (chief of staff, 2026-12-23):
# "follow-up no earlier than 2027-01-05". Each person gets one follow-up ever, so don't spend it on an empty office.
HOLD = re.compile(r"follow-?up no earlier than (\d{4}-\d{2}-\d{2})", re.I)
NOT_BEFORE = "2027-01-04"
FIRST_SINCE = "2026-12-10"  # the Dec 10 reset; earlier no-follow-up rows were held on purpose (on leave, unverified or filing-sourced addresses)


def council_names() -> dict[str, str]:
    names: dict[str, str] = {}
    for f in (ROOT / "municipalities.yaml", ROOT / "data" / "discovered.yaml"):
        if f.exists():
            for m in yaml.safe_load(f.read_text()) or []:
                if isinstance(m, dict) and m.get("slug"):
                    names[m["slug"].lower()] = m.get("name", m["slug"])
    return names


def portal_hosts(root: Path = ROOT) -> dict[str, str]:
    """custom portal subdomain (e.g. burlingtonpublishing) -> slug, from municipalities.yaml `host:` rows."""
    out: dict[str, str] = {}
    for f in (root / "municipalities.yaml", root / "data" / "discovered.yaml"):
        if f.exists():
            for m in yaml.safe_load(f.read_text()) or []:
                if isinstance(m, dict) and m.get("slug") and m.get("host"):
                    out[str(m["host"]).lower().removeprefix("https://").split(".", 1)[0]] = m["slug"].lower()
    return out


def url_slug(url: str, hosts: dict[str, str] | None = None) -> str:
    """Council slug of an eScribe URL ('' if none): a custom host from portal_hosts(), else pub-<slug>."""
    m = SLUG.search(url or "")
    if not m:
        return ""
    sub = m.group(1).lower()
    hosts = portal_hosts() if hosts is None else hosts
    if sub in hosts:
        return hosts[sub]
    return sub[4:] if sub.startswith("pub-") else ""


def followup_template(first_template: str) -> str:
    t = (first_template or "").strip().upper()
    return "Follow-up (A and B)" if t in {"A", "B"} else "Follow-up K (K, E, H, J)"


def due(rows: list[dict], suppression: list[dict], today: date, not_before: date,
        names: dict[str, str] | None = None, first_since: date = date.fromisoformat(FIRST_SINCE)) -> list[dict]:
    names = names if names is not None else council_names()
    hosts = portal_hosts()
    blocked = {(s.get("email_or_domain") or "").strip().lower() for s in suppression}
    done: set[str] = set()
    for r in rows:
        email = r["email"].strip().lower()
        if r["stage"] in {"followup", "reply"} or r["status"] in {"replied", "bounced"}:
            done.add(email)
    out, orgs_this_run = [], set()
    firsts = sorted((r for r in rows if r["stage"] == "initial"), key=lambda r: r["date"])
    for r in firsts:
        email = r["email"].strip().lower()
        domain = email.split("@")[-1]
        if (date.fromisoformat(r["date"]) < first_since or email in done or email in blocked or domain in blocked or r["segment"] in NOT_SALES_SEGMENTS
                or r["template"].lower().startswith("link")):
            continue
        first = date.fromisoformat(r["date"])
        when = max(first + timedelta(days=7), not_before)
        held = [date.fromisoformat(d) for d in HOLD.findall(r.get("notes") or "")]
        if held:
            when = max([when, *held])
        slug = url_slug(r.get("personalization_source_url") or "", hosts)
        council = names.get(slug, slug) if slug else ""
        org = re.sub(r"\s*\(.*\)$", "", r["organization"]).strip().lower()
        if when <= today:
            status = "next run (same firm)" if org in orgs_this_run else "due"
            if status == "due":
                orgs_this_run.add(org)
        else:
            status = f"from {when.isoformat()}"
        out.append({
            "first_email": r["date"], "status": status, "email": r["email"].strip(), "name": r["name"],
            "organization": r["organization"], "segment": r["segment"], "template": followup_template(r["template"]),
            "council": council, "thread_id": r["thread_id"],
            "fresh_items": f'python tools/council_report.py "{council}" --since {r["date"]}' if council else "",
            # meetings the first email was already about (2026-12-28): their documents are not "newer"
            "first_meetings": sorted(set(MEETING_ID.findall(r.get("personalization_source_url") or ""))),
        })
    return out


def retired(rows: list[dict]) -> list[dict]:
    """First emails that went to a retired mailbox (status address_retired), with no follow-up or reply logged for that
    person under any address (chief of staff, 2026-12-30).

    Why: due() skips them, because the old address is in suppression.csv, so they dropped out of sight. Kim Mullin's Dec 22
    email hit a Wood Bull mailbox retired in the Davies Howe merger; a week later her new address was on her Davies Howe
    bio. These people never got the first email, so look for a published new address and send them their one follow-up
    there, in the same thread.
    """
    def who(r: dict) -> str:
        return (r.get("name") or "").strip().lower() or r["email"].strip().lower()

    handled = {who(r) for r in rows if r["stage"] in {"followup", "reply"}}
    return [r for r in rows if r["stage"] == "initial" and r["status"] == "address_retired" and who(r) not in handled]


def new_documents(queue: list[dict], excerpts_dir: Path | None = None) -> dict[tuple[str, str], int]:
    """(council, first_email) -> saved agenda/minutes documents for meetings AFTER the first email (chief of staff, 2026-12-23).

    Why: Follow-up K needs one item from the council that is newer than the first email. Over the holidays most councils
    had none, and finding that out meant running council_report.py 36 times. Zero means: use the A/B follow-up with an
    item from the latest issue, or wait for that council's January agenda to be posted.
    """
    excerpts_dir = excerpts_dir or ROOT / "data" / "excerpts"
    docs: dict[str, set[tuple[str, str]]] = {}
    for f in excerpts_dir.glob("*/*.json"):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        docs.setdefault(d.get("municipality") or "", set()).add((d.get("meeting_date") or "", f'{d.get("feed")}|{d.get("doc_key")}'))
    out = {}
    for q in queue:
        if q["council"]:
            same = {m.lower() for m in q.get("first_meetings") or []}
            out[(q["council"], q["first_email"])] = len({k for when, k in docs.get(q["council"], set())
                                                         if when > q["first_email"] and k.rsplit(":", 1)[-1].lower() not in same})
    return out


PLANNING_MEETING = re.compile(r"planning|council|committee of the whole|public meeting|development", re.I)
SKIP_MEETING = re.compile(r"cancel|closed|police|library|heritage|advisory|appeal|audit|bia|awards|tour|orientation|nominating", re.I)


def next_meetings(queue: list[dict], db: Path | None = None, today: str | None = None) -> dict[str, tuple[str, str]]:
    """council -> (date, name) of its next council or planning meeting on or after today, from data/radar.db (chief of staff, 2026-12-24).

    Why: on Jan 4 most follow-ups have no newer saved item yet. Whether to wait for the council's January agenda or send the
    A/B follow-up now depends on when that council next meets, which meant looking it up in the db by hand for 30 councils.
    """
    import sqlite3
    db = db or ROOT / "data" / "radar.db"
    today = today or date.today().isoformat()
    councils = {q["council"] for q in queue if q["council"]}
    out: dict[str, tuple[str, str]] = {}
    if not councils or not db.exists():
        return out
    con = sqlite3.connect(db)
    try:
        rows = con.execute("SELECT municipality, substr(start, 1, 10), name FROM meetings WHERE start >= ? ORDER BY start",
                           (today,)).fetchall()
    finally:
        con.close()
    for muni, when, name in rows:
        if muni in councils and muni not in out and PLANNING_MEETING.search(name or "") and not SKIP_MEETING.search(name or ""):
            out[muni] = (when, name)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--not-before", default=NOT_BEFORE)
    ap.add_argument("--first-since", default=FIRST_SINCE, help="only people first emailed on or after this date")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(LOG.open()))
    supp = list(csv.DictReader(SUPPRESSION.open())) if SUPPRESSION.exists() else []
    queue = due(rows, supp, date.fromisoformat(a.today), date.fromisoformat(a.not_before),
                first_since=date.fromisoformat(a.first_since))
    fresh = new_documents([q for q in queue if q["status"] == "due"])
    upcoming = next_meetings([q for q in queue if q["status"] == "due"], today=a.today)
    for q in queue:
        print(f'{q["status"]:<22} {q["first_email"]}  {q["template"]:<24} {q["segment"]:<11} '
              f'{q["organization"]} <{q["email"]}>  council: {q["council"] or "-"}  thread {q["thread_id"]}')
        if q["fresh_items"] and q["status"] == "due":
            n_new = fresh.get((q["council"], q["first_email"]), 0)
            hint = (f"{n_new} newer document(s): " if n_new else
                    "nothing newer saved yet (use the A/B follow-up with a latest-issue item, or wait for the January agenda): ")
            print(f'{"":<24}{hint}{q["fresh_items"]}')
            if not n_new and q["council"] in upcoming:
                when, name = upcoming[q["council"]]
                print(f'{"":<24}next meeting in the db: {when} {name}')
    for r in retired(rows):
        print(f'{"address retired":<22} {r["date"]}  {r["name"]}, {r["organization"]} <{r["email"]}>  thread {r["thread_id"]}: '
              "first email never arrived; find a published new address, then send the one follow-up there")
    n = sum(q["status"] == "due" for q in queue)
    print(f"{n} follow-up(s) due on {a.today} (of {len(queue)} people still owed one; at most 20 per run)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
