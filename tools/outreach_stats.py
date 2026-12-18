#!/usr/bin/env python3
"""Reply and bounce rates per template and segment, from outreach/log.csv.

People, not emails: a follow-up counts toward the person's first template. Only people whose first email is at
least --days old (default 7) count toward the reply rate, so a fresh batch doesn't look like a failure.
The "could be up to" column is the 95% upper limit on the true reply rate: with few sends, zero replies proves little.

  python tools/outreach_stats.py [--by template|segment] [--days 7]
"""
from __future__ import annotations

import argparse
import csv
from datetime import date
from math import comb
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "outreach" / "log.csv"
NOT_SALES = {"association", "media"}  # newsletter partnerships and link pitches


def upper_limit(replies: int, n: int) -> float:
    """Clopper-Pearson one-sided 95% upper bound, by bisection."""
    if n == 0 or replies >= n:
        return 1.0
    lo, hi = replies / n, 1.0
    for _ in range(50):
        p = (lo + hi) / 2
        cdf = sum(comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(replies + 1))
        lo, hi = (p, hi) if cdf > 0.05 else (lo, p)
    return hi


def stats(rows: list[dict], by: str = "template", days: int = 7, today: date | None = None) -> list[dict]:
    today = today or date.today()
    people: dict[str, dict] = {}
    for r in rows:
        email = r["email"].strip().lower()
        if r["segment"] in NOT_SALES:
            continue
        if r["stage"] == "initial":
            people[email] = {"key": r[by] or "?", "date": date.fromisoformat(r["date"]), "bounced": False, "replied": False}
        if email in people:
            people[email]["bounced"] |= r["status"] == "bounced" and r["stage"] == "initial"
            people[email]["replied"] |= r["status"] in ("replied", "opted_out")
    out = {}
    for p in people.values():
        for key in (p["key"], "ALL"):
            g = out.setdefault(key, {"key": key, "sent": 0, "bounced": 0, "waited": 0, "replied": 0})
            g["sent"] += 1
            g["bounced"] += p["bounced"]
            if not p["bounced"] and ((today - p["date"]).days >= days or p["replied"]):
                g["waited"] += 1
                g["replied"] += p["replied"]
    for g in out.values():
        g["upper"] = upper_limit(g["replied"], g["waited"])
    return sorted(out.values(), key=lambda g: (g["key"] == "ALL", -g["sent"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--by", choices=["template", "segment"], default="template")
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args(argv)
    with LOG.open(newline="") as f:
        rows = stats(list(csv.DictReader(f)), a.by, a.days)
    print(f"{a.by:<14}{'people':>7}{'bounced':>9}{f'{a.days}+ days':>10}{'replied':>9}  true rate could be up to")
    for g in rows:
        print(f"{g['key'][:13]:<14}{g['sent']:>7}{g['bounced']:>9}{g['waited']:>10}{g['replied']:>9}  {g['upper']:.0%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
