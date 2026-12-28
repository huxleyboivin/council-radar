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


ORG_STOP = {"ltd", "ltd.", "limited", "inc", "inc.", "llp", "corp", "corporation", "the", "and", "&", "co", "co.", "company",
            "consultants", "consulting", "associates", "planning", "homes", "services", "group", "law"}


def org_key(organization: str) -> str:
    """The distinctive part of a firm's name, to spot its own application in a council document (2026-12-28).

    "Zelinka Priamo Ltd." -> "zelinka priamo"; "Strik, Baldinelli, Moniz Ltd. (SBM)" -> "strik baldinelli";
    "CountryWide Homes" -> "countrywide". Empty when nothing distinctive is left.
    """
    name = re.sub(r"\(.*?\)", " ", organization or "").lower()
    words = [w.strip(",.") for w in name.split()]
    words = [w for w in words if w and w not in ORG_STOP]
    return " ".join(words[:2])


def names_prospect(text: str, organization: str) -> bool:
    key = org_key(organization)
    if not key:
        return False
    flat = re.sub(r"[\s,]+", " ", (text or "").lower())
    return key in flat


def newest_documents(queue: list[dict], excerpts_dir: Path | None = None) -> dict[tuple[str, str], dict]:
    """(council, first_email) -> the newest saved excerpt for a meeting after the first email.

    Skipped (chief of staff, 2026-12-28): documents of the meeting the first email was already about (its agenda, and its
    minutes or a re-saved copy), and documents that name the prospect's own firm. On Dec 28 five of the seven K drafts
    for Jan 4 pointed at the prospect's own application on the very agenda the first email quoted.
    """
    excerpts_dir = excerpts_dir or ROOT / "data" / "excerpts"
    wanted = {(q["council"], q["first_email"]): q for q in queue if q["council"]}
    out: dict[tuple[str, str], dict] = {}
    for f in sorted(excerpts_dir.glob("*/*.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        meeting = (d.get("doc_key") or "").rsplit(":", 1)[-1].lower()
        for (council, first), q in wanted.items():
            if d.get("municipality") != council or (d.get("meeting_date") or "") <= first:
                continue
            if meeting and meeting in {m.lower() for m in q.get("first_meetings") or []}:
                continue
            if names_prospect(d.get("excerpt") or "", q.get("organization") or ""):
                continue
            cur = out.get((council, first))
            if not cur or (d.get("meeting_date") or "") >= (cur.get("meeting_date") or ""):
                out[(council, first)] = d
    return out


ITEMS = ROOT / "outreach" / "followups" / "items.csv"
ITEM_FIELDS = ["thread_id", "item", "source_url", "written"]


def load_items(path: Path | None = None) -> dict[str, dict]:
    """thread_id -> a follow-up item already written and checked by hand (2026-12-28).

    Why: `draft` rewrites outreach/followups/<date>.md on the morning of the send, which erased any TODO filled in
    earlier. An item written here (in the document's own words, with its status) survives the re-run. An item starting
    with ISSUE means "the newer documents were read and hold nothing worth sending": the follow-up uses a latest-issue item.
    """
    path = path or ITEMS
    if not path.exists():
        return {}
    return {r["thread_id"]: r for r in csv.DictReader(path.open()) if (r.get("item") or "").strip()}


FEED_FOR_SEGMENT = {"energy": "energy", "datacentres": "datacentres"}
EDITION = {"energy": "energy", "housing": "housing", "datacentres": "data centres"}


def latest_issue_items(issues_dir: Path | None = None) -> dict[str, list[dict]]:
    """feed -> items of the newest issue of that feed in data/issues/ (newest first), each with its issue date."""
    issues_dir = issues_dir or ROOT / "data" / "issues"
    out: dict[str, list[dict]] = {}
    for feed in ("energy", "housing", "datacentres"):
        pat = "*-energy-findings.json" if feed == "energy" else f"*-{feed}-findings.json"
        files = sorted(issues_dir.glob(pat))
        if feed == "energy" and not files:
            files = sorted(issues_dir.glob("*-findings.json"))
        for f in reversed(files):
            try:
                items = json.loads(f.read_text())
            except (OSError, ValueError):
                continue
            if items:
                out[feed] = [{**i, "issue": f.name[:10]} for i in items]
                break
    texts = source_texts({i.get("source_url") for v in out.values() for i in v if i.get("source_url")})
    for v in out.values():
        for i in v:
            i["_source_text"] = texts.get(i.get("source_url") or "", "")
    return out


def _meeting_of(url: str) -> str:
    m = re.search(r"[?&]Id=([0-9a-f-]{36})", url or "", re.I)
    return m.group(1).lower() if m else (url or "")


def source_texts(urls: set[str], excerpts_dir: Path | None = None) -> dict[str, str]:
    """source_url -> saved excerpt text of every document of that meeting (agenda and minutes), to check who it names."""
    excerpts_dir = excerpts_dir or ROOT / "data" / "excerpts"
    wanted = {_meeting_of(u): u for u in urls if u}
    by_meeting: dict[str, str] = {}
    if not wanted:
        return {}
    for f in excerpts_dir.glob("*/*.json"):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        m = _meeting_of(d.get("url") or "")
        if m in wanted:
            by_meeting[m] = by_meeting.get(m, "") + "\n" + (d.get("excerpt") or "")
    return {u: by_meeting.get(m, "") for m, u in wanted.items()}


def surname(name: str) -> str:
    parts = [p for p in re.sub(r"\(.*?\)", " ", name or "").split() if not p.endswith(".")]
    return parts[-1].lower() if len(parts) >= 2 else ""


def about_prospect(item: dict, q: dict) -> bool:
    """True when the item, or the council document it comes from, names the prospect's firm or (for a named person) their
    surname. 2026-12-28: Pickering's 705 Kingston Road OLT item would have gone to Mark Joblin, who is the consultant
    delegation listed on that very item."""
    text = " ".join(str(item.get(k) or "") for k in ("proponent", "summary", "evidence", "headline", "_source_text"))
    if names_prospect(text, q.get("organization") or ""):
        return True
    last = surname(q.get("name") or "")
    return bool(last) and re.search(rf"\b{re.escape(last)}\b", text, re.I) is not None


def pick_issue_item(q: dict, items: dict[str, list[dict]], used: dict[str, int]) -> dict | None:
    """One latest-issue item for this prospect: their own council first, then the next unused item, never their own file."""
    feed = FEED_FOR_SEGMENT.get(q.get("segment") or "", "housing")
    pool = [i for i in items.get(feed, []) if not about_prospect(i, q)]
    if not pool:
        return None
    same = [i for i in pool if i.get("municipality") == q.get("council")]
    if same:
        return {**same[0], "feed": feed}
    n = used.get(feed, 0)
    used[feed] = n + 1
    return {**pool[n % len(pool)], "feed": feed}


def email_i(q: dict, item: dict) -> str:
    """Follow-up I: one real item from the latest issue, for anyone with nothing newer from their council and no next meeting."""
    hi = f"Hi {first_name(q['name'])}," if first_name(q["name"]) else "Hello,"
    md = item.get("meeting_date") or ""
    when = datetime.fromisoformat(md).strftime("%B %-d") if md else ""
    where = short_council(item.get("municipality") or "")
    lead = (f"Nothing new from {short_council(q['council'])} since my last note, so here is one from this week's "
            f"{EDITION[item['feed']]} issue instead" if q.get("council") and item.get("municipality") != q.get("council")
            else f"One from this week's {EDITION[item['feed']]} issue")
    status = {"decided": "decided", "on_agenda": "on the agenda", "presented": "presented"}.get(item.get("status") or "", "")
    return (f"{hi}\n\n{lead}: {where}, {when}{' (' + status + ')' if status else ''}. {item.get('headline')}. "
            f"In the document's words: \"{item.get('evidence')}\"\n\n"
            "If you tell me which councils you work in, I'll send a one-page list for each, with the source documents. "
            f"It's free, and this is the last time I'll follow up.\n\n{FOOTER}")


def email_w(q: dict, meeting: dict) -> str:
    hi = f"Hi {first_name(q['name'])}," if first_name(q["name"]) else "Hello,"
    c = short_council(q["council"])
    return (f"{hi}\n\n{c}'s next {meeting['name']} is on {_day(meeting['start'])}. When its agenda is posted, I'll send you "
            f"the planning and development items on it, each with its source document, the same day. Just reply \"yes\".\n\n"
            f"It's free, there's nothing to sign up for, and this is the last time I'll follow up.\n\n{FOOTER}")


def email_k(q: dict, doc: dict, item: str = "") -> str:
    hi = f"Hi {first_name(q['name'])}," if first_name(q["name"]) else "Hello,"
    c = short_council(q["council"])
    md = doc.get("meeting_date") or ""
    when = datetime.fromisoformat(md).strftime("%B %-d") if md else "[date]"
    what = item.strip() or f"[TODO: one item from \"{doc.get('doc_title')}\", in the document's own words, with its status]"
    return (f"{hi}\n\nOne more from {c} since my last note: {when}, {doc.get('meeting_name')}: {what}\n\n"
            "If you tell me which councils you work in, I'll send a one-page list for each, with the source documents. "
            f"It's free, and this is the last time I'll follow up.\n\n{FOOTER}")


def render(queue: list[dict], meetings: dict[str, dict], docs: dict[tuple[str, str], dict], today: str,
           items: dict[str, dict] | None = None, issue_items: dict[str, list[dict]] | None = None) -> str:
    """Every due follow-up as a finished email where we can (2026-12-28: hand-written items and latest-issue items too).

    Order of choice: an item already written in outreach/followups/items.csv (finished K); a newer document from the
    council (K, item still to write); the council's next meeting (W); otherwise one real item from the latest issue (I),
    never the prospect's own file. True A/B first emails also get I (the A/B follow-up quotes the latest issue).
    """
    items = items or {}
    issue_items = issue_items or {}
    used: dict[str, int] = {}
    due_now = [q for q in queue if q["status"] == "due"]
    counts = {"W": 0, "K": 0, "K-todo": 0, "I": 0, "open": 0}
    blocks = []
    for i, q in enumerate(due_now, 1):
        key = (q["council"], q["first_email"])
        head = (f"## {i}. {q['name'] or q['organization']}, {q['organization']} ({q['email']}) · {q['segment']} · "
                f"{q['council'] or 'no council on file'}\n\nReply in thread `{q['thread_id']}` (first email {q['first_email']}). ")
        subj = "**Subject:** Re: (the first email's subject)\n\n"
        manual = items.get(q["thread_id"])
        use_issue = bool(manual) and manual["item"].strip().upper().startswith("ISSUE")  # newer docs checked: nothing worth sending
        if manual and not use_issue and not q["template"].startswith("Follow-up (A"):
            counts["K"] += 1
            hi = f"Hi {first_name(q['name'])}," if first_name(q["name"]) else "Hello,"
            body = (f"{hi}\n\nOne more from {short_council(q['council'])} since my last note: {manual['item'].strip()}\n\n"
                    "If you tell me which councils you work in, I'll send a one-page list for each, with the source documents. "
                    f"It's free, and this is the last time I'll follow up.\n\n{FOOTER}")
            blocks.append(head + f"**Follow-up K, finished** (item from outreach/followups/items.csv, written {manual.get('written')}; "
                          f"source {manual.get('source_url')}). Template `followup-K` in log.csv.\n\n{subj}{body}")
        elif key in docs and not use_issue and not q["template"].startswith("Follow-up (A"):
            counts["K-todo"] += 1
            d = docs[key]
            blocks.append(head + f"**Follow-up K.** Write the item from the source first: {d.get('url')} "
                          f"(or add it to outreach/followups/items.csv so a re-run keeps it)\n\n{subj}{email_k(q, d)}")
        elif q["council"] in meetings and not use_issue and not q["template"].startswith("Follow-up (A"):
            counts["W"] += 1
            m = meetings[q["council"]]
            blocks.append(head + f"**Follow-up W.** Meeting: {m['start'][:10]} {m['name']} (meeting_id {m['meeting_id']}; "
                          f"{m['url']}). If they reply \"yes\", add them to outreach/agenda_watch.csv.\n\n"
                          f"{subj}{email_w(q, m)}")
        else:
            it = pick_issue_item(q, issue_items, used)
            if it:
                counts["I"] += 1
                blocks.append(head + f"**Follow-up I** (item from the {it['issue']} {it['feed']} issue; source {it.get('source_url')}). "
                              f"Template `followup-I` in log.csv.\n\n{subj}{email_i(q, it)}")
            else:
                counts["open"] += 1
                blocks.append(head + "No newer item, no upcoming meeting and no usable latest-issue item: write the A/B follow-up by hand.")
    top = [f"# Follow-ups for {today} (drafted by tools/agenda_watch.py)", "",
           f"{len(due_now)} due: {counts['K']} Follow-up K finished, {counts['K-todo']} Follow-up K (item to write from the source), "
           f"{counts['W']} Follow-up W (next-meeting offer), {counts['I']} Follow-up I (latest-issue item), {counts['open']} to write by hand. "
           "At most 20 per run; one person per firm per run is already applied.",
           "Re-run `python tools/agenda_watch.py draft` on the morning you send, after the daily collect and the weekly issue: a newly "
           "posted agenda turns a W or I into a K, and I items come from the newest issue. Run `tools/outreach_check.py` before each "
           "send. No URLs in the emails.", ""]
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
    text = render(queue, next_meeting_rows({q["council"] for q in due_now if q["council"]}, a.today), newest_documents(due_now), a.today,
                  items=load_items(), issue_items=latest_issue_items())
    if a.stdout:
        print(text, end="")
    else:
        out = ROOT / "outreach" / "followups" / f"{a.today}.md"
        out.write_text(text)
        print(f"wrote {out.relative_to(ROOT)}: {text.splitlines()[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
