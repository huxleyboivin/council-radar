"""Cheap keyword pass: cut each document down to the passages a feed could care about."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config

WINDOW = 1500        # characters of context on each side of a hit
MAX_CHARS = 14000    # cap on text sent to the model per document per feed


@dataclass
class Feed:
    key: str
    title: str
    audience: str
    patterns: list[re.Pattern]
    categories: list[str]
    enabled: bool = True
    collect: bool = False  # beta: save excerpts in the daily run, but no issue is built or sent
    # boilerplate that contains a pattern but is never news (statutory appeal notices, legal descriptions):
    # masked out before matching, so a document that only has these is not saved for the weekly read
    ignore: list[re.Pattern] = field(default_factory=list)
    # meetings (by name) where only a narrower pattern set counts, e.g. Committee of Adjustment agendas, whose every
    # file cites zoning, site plans, subdivisions and the OLT; there only a variance tied to a sizeable project is news
    narrow_meetings: re.Pattern | None = None
    narrow_patterns: list[re.Pattern] = field(default_factory=list)


def load_feeds(path: Path | None = None) -> dict[str, Feed]:
    raw = yaml.safe_load((path or config.ROOT / "feeds.yaml").read_text())
    feeds = {}
    for key, f in raw.items():
        feeds[key] = Feed(
            key=key,
            title=f["title"],
            audience=" ".join(str(f.get("audience", "")).split()),
            patterns=[re.compile(p, re.I) for p in f["patterns"]],
            categories=list(f.get("categories", [])),
            enabled=bool(f.get("enabled", True)),
            collect=bool(f.get("collect", False)),
            ignore=[re.compile(p, re.I) for p in f.get("ignore", []) or []],
            narrow_meetings=re.compile(f["narrow"]["meetings"], re.I) if f.get("narrow") else None,
            narrow_patterns=[re.compile(p, re.I) for p in (f.get("narrow") or {}).get("patterns", [])],
        )
    return feeds


def excerpt(text: str, feed: Feed, meeting_name: str = "") -> tuple[int, str]:
    """Return (hit_count, merged context windows) for a document; ("", 0) if nothing matches."""
    patterns = feed.patterns
    if feed.narrow_meetings is not None and meeting_name and feed.narrow_meetings.search(meeting_name):
        patterns = feed.narrow_patterns
    masked = text
    for p in feed.ignore:  # same-length blanks keep offsets, so windows still come from the original text
        masked = p.sub(lambda m: " " * len(m.group(0)), masked)
    spans = []
    for p in patterns:
        for m in p.finditer(masked):
            spans.append((max(0, m.start() - WINDOW), min(len(text), m.end() + WINDOW)))
    if not spans:
        return 0, ""
    spans.sort()
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    parts, total = [], 0
    for s, e in merged:
        chunk = text[s:e]
        if total + len(chunk) > MAX_CHARS:
            chunk = chunk[: MAX_CHARS - total]
        parts.append(chunk)
        total += len(chunk)
        if total >= MAX_CHARS:
            break
    return len(spans), "\n...\n".join(parts)
