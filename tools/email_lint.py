#!/usr/bin/env python3
"""Check every written email in outreach/ready/*.md and outreach/followups/*.md before it is sent.

Why (chief of staff, 2026-12-29): January 4 to 8 is a copy-and-send week. About 45 finished emails (35 follow-ups and
10 report-first K emails) sit in markdown files written by hand and by tools/agenda_watch.py over the holiday. The
outreach rules (ops/outreach_task.md) say: no URL or bare domain in any email (the Gmail connector rewrites links,
ops/gmail_link_wrapping.md), the CASL footer and the "no thanks" line in every email, never anyone in suppression.csv,
one initial email per person, and refresh a ready email's council items if its file is more than 7 days old. Nothing
checked those files as a whole, so one stray link or a stale file would only be caught by reading 45 emails by eye.

    python tools/email_lint.py [--today 2027-01-04] [files ...]

Prints one line per email: OK, SENT (a ready email whose address is already in log.csv as an initial email, so it
has gone out), STALE (ready file older than 7 days AND its council has saved documents in data/excerpts since the file
was written: refresh the items from those first), or ERROR with the reasons. A ready file older than 7 days whose
council has posted nothing since (the usual case over the holidays) stays OK, with a note, because there is nothing
newer to refresh it with.
HOLD (chief of staff, 2026-12-31): the heading says "(address pending ...)" instead of an address, because the address
still waits on a check (usually a browser-desk row: Cloudflare-protected bios can't be read from a cloud run). The text
is still checked; once the address is confirmed, put it in the heading and the email becomes OK. Not an error.
Exits 1 if any email has an ERROR.

Then a SAME FIRM list (chief of staff, 2026-12-30): unsent emails, ready or follow-up, whose addresses share a domain, e.g.
Davies Howe's Mark Flowers (follow-up) and Kim Mullin (follow-up to her new address), or two MHBC planners. The rule is one
person per organization per run, so send them on different days. It's a reminder, not an error.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys

import yaml
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOOTER_ADDRESS = "230 Regina Street North, Waterloo, ON"
MAX_AGE_DAYS = 7

URL_RE = re.compile(r"https?://|www\.", re.I)
# A bare domain such as getcouncilradar.ca or firm.com. Decimals ("1.5") and initials ("J. Mark") don't match.
DOMAIN_RE = re.compile(r"\b[a-z0-9][a-z0-9-]*\.(?:ca|com|org|net|law|info|io|co|gov|on\.ca)\b", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
HEAD_EMAIL_RE = re.compile(r"\(([^()\s]+@[^()\s]+)\)")
PENDING_RE = re.compile(r"\(address pending\b[^()]*\)", re.I)
WRITTEN_RE = re.compile(r"\((?:[^()]*?,\s*)?(\d{4}-\d{2}-\d{2})\)")


def split_emails(text: str) -> list[dict]:
    """Each '## ' heading starts one email; the email text runs from its **Subject:** line to 'Sources:' or the end."""
    blocks = re.split(r"(?m)^## ", text)[1:]
    out = []
    for b in blocks:
        heading, _, rest = b.partition("\n")
        rest = re.split(r"(?m)^---\s*$", rest)[0]
        m = re.search(r"(?m)^\*\*Subject:\*\*", rest)
        body = rest[m.start():] if m else ""
        body = re.split(r"(?m)^Sources?:", body)[0]
        hm = HEAD_EMAIL_RE.search(heading)
        out.append({"heading": heading.strip(), "email": (hm.group(1).lower() if hm else ""), "body": body,
                    "pending": bool(PENDING_RE.search(heading)) and not hm})
    return out


def load_suppression(root: Path) -> tuple[set[str], set[str]]:
    emails, domains = set(), set()
    p = root / "outreach" / "suppression.csv"
    if p.exists():
        for r in csv.DictReader(p.open(newline="", encoding="utf-8")):
            v = (r.get("email_or_domain") or "").strip().lower()
            if not v:
                continue
            (emails if "@" in v else domains).add(v.lstrip("@"))
    return emails, domains


def load_initials(root: Path) -> set[str]:
    p = root / "outreach" / "log.csv"
    if not p.exists():
        return set()
    return {(r.get("email") or "").strip().lower() for r in csv.DictReader(p.open(newline="", encoding="utf-8"))
            if (r.get("stage") or "") == "initial"}


def written_date(path: Path, text: str) -> date | None:
    first = text.splitlines()[0] if text else ""
    m = WRITTEN_RE.search(first)
    if m:
        return date.fromisoformat(m.group(1))
    m = re.search(r"(\d{4}-\d{2}-\d{2})", path.name)
    return date.fromisoformat(m.group(1)) if m else None


def council_slugs(root: Path) -> dict[str, str]:
    """council name (lower case) -> slug, from municipalities.yaml."""
    out: dict[str, str] = {}
    for f in (root / "municipalities.yaml", root / "data" / "discovered.yaml"):
        if f.exists():
            for m in yaml.safe_load(f.read_text()) or []:
                if isinstance(m, dict) and m.get("slug") and m.get("name"):
                    out[m["name"].strip().lower()] = m["slug"].lower()
    return out


def heading_slugs(heading: str, names: dict[str, str]) -> list[str]:
    """The council(s) after the last ' · ' of a heading, e.g. '... · City of Kitchener; Township of Woolwich'."""
    tail = heading.rsplit("·", 1)[-1]
    return [names[p.strip().lower()] for p in re.split(r"[;,]", tail) if p.strip().lower() in names]


def newer_documents(root: Path, slugs: list[str], since: date) -> int:
    """How many distinct documents of these councils were saved to data/excerpts after `since`."""
    seen = set()
    ex = root / "data" / "excerpts"
    if not ex.exists():
        return 0
    for d in ex.iterdir():
        try:
            saved = date.fromisoformat(d.name)
        except ValueError:
            continue
        if saved <= since:
            continue
        for f in d.glob("*.json"):
            feed_slug = f.name.split("__", 1)[-1]
            if any(feed_slug.startswith(s + "_") for s in slugs):
                seen.add(feed_slug)
    return len(seen)


def problems(body: str) -> list[str]:
    errs = []
    if not body.strip():
        return ["no **Subject:** line, so no email text was found"]
    stripped = EMAIL_RE.sub("", body)
    if URL_RE.search(stripped):
        errs.append("contains a URL")
    else:
        d = DOMAIN_RE.search(stripped)
        if d:
            errs.append(f"contains a bare domain ({d.group(0)})")
    if EMAIL_RE.search(body):
        errs.append("contains an email address")
    if FOOTER_ADDRESS not in body:
        errs.append("missing the CASL footer address")
    if '"no thanks"' not in body and "“no thanks”" not in body:
        errs.append('missing the reply "no thanks" opt-out line')
    if "\u2014" in body:
        errs.append("contains an em dash")
    return errs


def lint(files: list[Path], today: date, root: Path = ROOT) -> list[tuple[str, Path, str, str]]:
    sup_emails, sup_domains = load_suppression(root)
    initials = load_initials(root)
    names = council_slugs(root)
    results = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        is_ready = f.parent.name == "ready"
        written = written_date(f, text)
        for e in split_emails(text):
            addr = e["email"]
            if is_ready and addr and addr in initials:
                # Already sent: history, even if the address has since been suppressed (a bounce or a retired mailbox).
                results.append(("SENT", f, e["heading"], "already in log.csv as an initial email"))
                continue
            errs = problems(e["body"])
            if addr and (addr in sup_emails or addr.split("@")[-1] in sup_domains):
                errs.append("address is in suppression.csv")
            if not addr and not e.get("pending"):
                errs.append("no (address) in the heading")
            if errs:
                results.append(("ERROR", f, e["heading"], "; ".join(errs)))
            elif not addr:
                results.append(("HOLD", f, e["heading"], "address not confirmed yet: don't send until it is in the heading"))
            elif is_ready and written and (today - written).days > MAX_AGE_DAYS:
                age = (today - written).days
                slugs = heading_slugs(e["heading"], names)
                n = newer_documents(root, slugs, written) if slugs else -1
                if n == 0:
                    results.append(("OK", f, e["heading"],
                                    f"written {written} ({age} days ago); nothing newer saved from this council, send as written"))
                else:
                    what = f"{n} newer document(s) saved from this council" if n > 0 else "council not recognised"
                    results.append(("STALE", f, e["heading"],
                                    f"written {written} ({age} days ago); {what}: refresh the council items before sending"))
            else:
                results.append(("OK", f, e["heading"], ""))
    return results


FREEMAIL = {"gmail.com", "outlook.com", "hotmail.com", "yahoo.com", "yahoo.ca", "rogers.com", "bell.net", "icloud.com"}


def same_firm(files: list[Path], root: Path = ROOT) -> dict[str, list[str]]:
    """domain -> headings of unsent emails at that domain, only where 2 or more share it."""
    initials = load_initials(root)
    by_domain: dict[str, list[str]] = {}
    for f in files:
        is_ready = f.parent.name == "ready"
        for e in split_emails(f.read_text(encoding="utf-8")):
            addr = e["email"]
            if not addr or (is_ready and addr in initials):
                continue
            domain = addr.split("@")[-1]
            if domain in FREEMAIL:
                continue
            by_domain.setdefault(domain, []).append(f"{f.parent.name}/{f.name}: {e['heading'][:70]}")
    return {d: h for d, h in sorted(by_domain.items()) if len(h) > 1}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = ap.parse_args(argv)
    files = a.files or sorted((ROOT / "outreach" / "ready").glob("*.md")) + sorted((ROOT / "outreach" / "followups").glob("*.md"))
    res = lint(files, a.today)
    for status, f, heading, why in res:
        print(f"{status:5} {f.parent.name}/{f.name}  {heading[:90]}" + (f"  -- {why}" if why else ""))
    counts = {s: sum(1 for r in res if r[0] == s) for s in ("OK", "HOLD", "SENT", "STALE", "ERROR")}
    print(" ".join(f"{k} {v}" for k, v in counts.items()))
    firms = same_firm(files)
    if firms:
        print("SAME FIRM (one person per organization per run: send these on different days)")
        for d, heads in firms.items():
            print(f"  {d}")
            for h in heads:
                print(f"    {h}")
    return 1 if counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
