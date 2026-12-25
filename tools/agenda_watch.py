#!/usr/bin/env python3
"""Finished January follow-ups, and the "agenda watch" offer they make (weekly review, 2026-12-25).

Why: 35 people are owed their one follow-up from Jan 4, and on Dec 25 27 of their councils had nothing newer than the
first email, because councils barely met over the holidays. Follow-up K needs a new item; the fallback (A/B follow-up with
a latest-issue item) says nothing about the reader's own council and asks for a list of councils, a bigger ask than
most cold readers answer. But almost every one of those councils has a dated planning or council meeting in January
already listed in data/radar.db. So the follow-up for them is **Follow-up W**: "<Council>'s next <meeting> is on
<date>. When its agenda is posted, I'll send you the planning items on it, with the source documents. Just reply
'yes'." One word to reply, about the reader's own council, with a date on it, and we can always deliver it.

  python tools/agenda_watch.py draft [--today 2027-01-04]   # writes outreach/followups/<today>.md
  python tools/agenda_watch.py due   [--today 2027-01-08]   # watched meetings whose agenda is now saved: send the list

`draft` gives every due person one finished email:
  - Follow-up W when the council has nothing newer but a next meeting (the meeting date and name come from the db);
  - Follow-up K, with the newest saved document named and the item left as TODO, when there is something newer
    (the sender writes the item from the document's own text, as ops/outreach_task.md requires);
  - a note to use the A/B follow-up when we know neither.
Re-run it on the morning of each send, after the daily collect: agendas post and the choice changes.

When someone replies "yes": add a row to outreach/agenda_watch.csv (email, name, council, meeting_id, meeting_date,
meeting_name, thread_id, requested, sent). `due` then lists each watched meeting whose documents are saved, with the
council_report.py command that drafts the list. Send it in their thread, then fill `sent`.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "outreach" / "log.csv"
SUPPRESSION = ROOT / "outreach" / "suppression.csv"
WATCH = ROOT / "outreach" / "agenda_watch.csv"
WATCH_FIELDS = ["email", "name", "council", "meeting_id", "meeting_date", "meeting_name", "thread_id", "requested", "sent"]
FOOTER = ("Huxley Boivin\nCouncil Radar · 230 Regina Street North, Waterloo, ON\n"
          'If you\'d rather not hear from me again, just reply "no thanks".')
TITLE_PREFIXES = ("j.", "mr.", "ms.", "dr.")

_spec = importlib.util.spec_from_file_location("followups_due", ROOT / "tools" / "followups_due.py")
fd = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("followups_due", fd)
_spec.loader.exec_module(fd)


def first_name(name: str) -> str:
    parts = [p for p in (name or "").split() if p.lower() not in TITLE_PREFIXES and not (len(p) == 2 and p.endswith("."))]
    return parts[0] if parts else ""


def short_council(council: str) -> str:
    """'City of Markham' -> 'Markham'; 'County of Brant' -> 'Brant County' ('Brant' alone reads like Brantford)."""
    if council.startswith("County of "):
        return council[len("County of "):] + " County"
    for p in ("City of ", "Town of ", "Township of ", "Municipality of ", "Village of "):
        if council.startswith(p):
            return council[len(p):]
    return council


def _day(iso: str) -> str:
    d = datetime.fromisoformat(iso)
    return d.strftime("%A, %B %-d")


MIN_LEAD_DAYS = 3  # the promise is "when its agenda is posted": a meeting this close has usually posted already
SPECIAL = re.compile(r"special", re.I)  # special meetings are often one-item (budget, closed session): don't promise one


def next_meeting_rows(councils: set[str], today: str, db: Path | None = None) -> dict[str, dict]:
    """council -> {meeting_id, start, name, url}: its next council or planning meeting at least MIN_LEAD_DAYS away,
    not a special meeting, and with no document saved yet (so "when its agenda is posted" is still true).
    Same kinds of meeting as followups_due.next_meetings, plus the id the watch needs."""
    db = db or ROOT / "data" / "radar.db"
    out: dict[str, dict] = {}
    if not councils or not db.exists():
        return out
    earliest = (date.fromisoformat(today) + timedelta(days=MIN_LEAD_DAYS)).isoformat()
    con = sqlite3.connect(db)
    try:
        rows = con.execute("SELECT meeting_id, municipality, start, name, url FROM meetings WHERE start >= ? ORDER BY start",
                           (earliest,)).fetchall()
        posted = {r[0] for r in con.execute("SELECT DISTINCT meeting_id FROM documents WHERE status = 'ok'")}
    finally:
        con.close()
    for mid, muni, start, name, url in rows:
        if (muni in councils and muni not in out and mid not in posted and fd.PLANNING_MEETING.search(name or "")
                and not fd.SKIP_MEETING.search(name or "") and not SPECIAL.search(name or "")):
            out[muni] = {"meeting_id": mid, "start": start, "name": name, "url": url}
    return out


def newest_documents(queue: list[dict], excerpts_dir: Path | None = None) -> dict[tuple[str, str], dict]:
    """(council, first_email) -> the newest saved excerpt for a meeting after the first email."""
    excerpts_dir = excerpts_dir or ROOT / "data" / "excerpts"
    wanted = {(q["council"], q["first_email"]) for q in queue if q["council"]}
    out: dict[tuple[str, str], dict] = {}
    for f in sorted(excerpts_dir.glob("*/*.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        for council, first in wanted:
            if d.get("municipality") == council and (d.get("meeting_date") or "") > first:
                cur = out.get((council, first))
                if not cur or (d.get("meeting_date") or "") >= (cur.get("meeting_date") or ""):
                    out[(council, first)] = d
    return out


def email_w(q: dict, meeting: dict) -> str:
    hi = f"Hi {first_name(q['name'])}," if first_name(q["name"]) else "Hello,"
    c = short_council(q["council"])
    return (f"{hi}\n\n{c}'s next {meeting['name']} is on {_day(meeting['start'])}. When its agenda is posted, I'll send you "
            f"the planning and development items on it, each with its source document, the same day. Just reply \"yes\".\n\n"
            f"It's free, there's nothing to sign up for, and this is the last time I'll follow up.\n\n{FOOTER}")


def email_k(q: dict, doc: dict) -> str:
    hi = f"Hi {first_name(q['name'])}," if first_name(q["name"]) else "Hello,"
    c = short_council(q["council"])
    md = doc.get("meeting_date") or ""
    when = datetime.fromisoformat(md).strftime("%B %-d") if md else "[date]"
    return (f"{hi}\n\nOne more from {c} since my last note: {when}, {doc.get('meeting_name')}: "
            f"[TODO: one item from \"{doc.get('doc_title')}\", in the document's own words, with its status].\n\n"
            "If you tell me which councils you work in, I'll send a one-page list for each, with the source documents. "
            f"It's free, and this is the last time I'll follow up.\n\n{FOOTER}")


def render(queue: list[dict], meetings: dict[str, dict], docs: dict[tuple[str, str], dict], today: str) -> str:
    due_now = [q for q in queue if q["status"] == "due"]
    counts = {"W": 0, "K": 0, "A/B": 0}
    blocks = []
    for i, q in enumerate(due_now, 1):
        key = (q["council"], q["first_email"])
        head = (f"## {i}. {q['name'] or q['organization']}, {q['organization']} ({q['email']}) · {q['segment']} · "
                f"{q['council'] or 'no council on file'}\n\nReply in thread `{q['thread_id']}` (first email {q['first_email']}). ")
        if q["template"].startswith("Follow-up (A"):
            counts["A/B"] += 1
            blocks.append(head + "First email was A or B: use the A/B follow-up with an item from the latest issue in data/issues/.")
        elif key in docs:
            counts["K"] += 1
            d = docs[key]
            blocks.append(head + f"**Follow-up K.** Write the item from the source first: {d.get('url')}\n\n"
                          f"**Subject:** Re: (the first email's subject)\n\n{email_k(q, d)}")
        elif q["council"] in meetings:
            counts["W"] += 1
            m = meetings[q["council"]]
            blocks.append(head + f"**Follow-up W.** Meeting: {m['start'][:10]} {m['name']} (meeting_id {m['meeting_id']}; "
                          f"{m['url']}). If they reply \"yes\", add them to outreach/agenda_watch.csv.\n\n"
                          f"**Subject:** Re: (the first email's subject)\n\n{email_w(q, m)}")
        else:
            counts["A/B"] += 1
            blocks.append(head + "No newer item and no upcoming meeting saved: use the A/B follow-up with an item from the latest issue.")
    top = [f"# Follow-ups for {today} (drafted by tools/agenda_watch.py)", "",
           f"{len(due_now)} due: {counts['W']} Follow-up W (next-meeting offer), {counts['K']} Follow-up K (item to write from the "
           f"source), {counts['A/B']} A/B. At most 20 per run; one person per firm per run is already applied.",
           "Re-run `python tools/agenda_watch.py draft` on the morning you send, after the daily collect: a newly posted agenda "
           "turns a W into a K. Run `tools/outreach_check.py` before each send. No URLs in the emails.", ""]
    return "\n".join(top) + "\n---\n\n" + "\n\n---\n\n".join(blocks) + "\n"


def watch_due(watch: list[dict], db: Path | None = None) -> list[dict]:
    """Watched meetings not yet sent whose agenda documents are saved in the db."""
    db = db or ROOT / "data" / "radar.db"
    pending = [w for w in watch if not (w.get("sent") or "").strip()]
    if not pending or not db.exists():
        return []
    con = sqlite3.connect(db)
    try:
        out = []
        for w in pending:
            n = con.execute("SELECT COUNT(*) FROM documents WHERE meeting_id = ? AND (status IS NULL OR status != 'error')",
                            (w["meeting_id"],)).fetchone()[0]
            if n:
                out.append({**w, "documents": n})
        return out
    finally:
        con.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["draft", "due"])
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--not-before", default=fd.NOT_BEFORE)
    ap.add_argument("--stdout", action="store_true", help="print instead of writing outreach/followups/<today>.md")
    a = ap.parse_args(argv)
    if a.command == "due":
        watch = list(csv.DictReader(WATCH.open())) if WATCH.exists() else []
        ready = watch_due(watch)
        for w in ready:
            print(f"{w['meeting_date']} {w['council']}: {w['meeting_name']} has {w['documents']} document(s) saved. Send "
                  f"{w['name'] or w['email']} the list in thread {w['thread_id']}: python tools/council_report.py "
                  f"\"{w['council']}\" --since {w['meeting_date']}")
        print(f"{len(ready)} watched meeting(s) ready to send (of {sum(not (w.get('sent') or '').strip() for w in watch)} waiting)")
        return 0
    rows = list(csv.DictReader(LOG.open()))
    supp = list(csv.DictReader(SUPPRESSION.open())) if SUPPRESSION.exists() else []
    queue = fd.due(rows, supp, date.fromisoformat(a.today), date.fromisoformat(a.not_before))
    due_now = [q for q in queue if q["status"] == "due"]
    text = render(queue, next_meeting_rows({q["council"] for q in due_now if q["council"]}, a.today), newest_documents(due_now), a.today)
    if a.stdout:
        print(text, end="")
    else:
        out = ROOT / "outreach" / "followups" / f"{a.today}.md"
        out.write_text(text)
        print(f"wrote {out.relative_to(ROOT)}: {text.splitlines()[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
