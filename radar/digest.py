"""Render a weekly issue (Markdown, which Buttondown sends natively) from findings."""
from __future__ import annotations

from datetime import date

SECTIONS = [
    ("support_granted", "Support granted"),
    ("support_denied", "Support refused, deferred or not yet given"),
    ("support_request", "New support requests"),
    ("policy_protocol", "New council protocols and criteria"),
    ("zoning_bylaw", "Zoning, official plan and by-law changes"),
    ("delegation", "Coming up: delegations and presentations"),
    ("other_relevant", "Also on the radar"),
]
HOUSING_SECTIONS = [
    ("opa", "Official plan amendments"),
    ("zba", "Zoning by-law amendments"),
    ("subdivision_condo", "Plans of subdivision and condominium"),
    ("site_plan", "Site plans"),
    ("minor_variance_major", "Major variances"),
    ("servicing_allocation", "Servicing allocation"),
    ("olt_appeal", "Ontario Land Tribunal"),
    ("mzo", "Minister's zoning orders"),
    ("dc_cip_incentive", "Development charges and incentives"),
    ("target_funding", "Housing targets and funding"),
    ("provincial_rollout", "Provincial rules, local rollout"),
    ("other_relevant", "Also on the radar"),
]
DATACENTRE_SECTIONS = [
    ("pause_icbl", "Pauses and interim control by-laws"),
    ("site_application", "Sites and applications"),
    ("land_use_policy", "Zoning, official plan and studies"),
    ("servicing_power", "Water, wastewater and power"),
    ("provincial_response", "Responses to the Province"),
    ("delegation", "Coming up: delegations and presentations"),
    ("other_relevant", "Also on the radar"),
]
SECTIONS_BY_FEED = {"housing": HOUSING_SECTIONS, "datacentres": DATACENTRE_SECTIONS}
LARGEST_MIN_UNITS = 100
STATUS_LABEL = {"decided": "Decided", "recommended": "Staff recommendation", "on_agenda": "On agenda",
                "presented": "Presented", "information": "For information"}


def _get(f, k):
    try:
        return f[k]
    except (KeyError, IndexError):
        return None


def _units(f) -> int:
    try:
        return int(_get(f, "units") or 0)
    except (TypeError, ValueError):
        return 0


def _item(f) -> list[str]:
    bits = [b for b in (_get(f, "technology"),
                        f"{_get(f, 'capacity_mw'):g} MW" if _get(f, "capacity_mw") else None,
                        f"{_units(f):,} units" if _units(f) else None,
                        _get(f, "proponent")) if b]
    out = [f"### {_get(f, 'municipality')}: {_get(f, 'headline')}"]
    meta = f"{STATUS_LABEL.get(_get(f, 'status'), 'Update')} · {_get(f, 'meeting_name') or 'Council'}"
    if _get(f, "meeting_date"):
        meta += f" · {_get(f, 'meeting_date')}"
    if bits:
        meta += " · " + " · ".join(bits)
    out += [f"*{meta}*", "", _get(f, "summary") or ""]
    if _get(f, "evidence"):
        out += ["", f"> \"{_get(f, 'evidence')}\""]
    if _get(f, "source_url"):
        out += ["", f"[Read the source document]({_get(f, 'source_url')})"]
    out.append("")
    return out


def render(findings, feed_title: str, issue_date: date | None = None, intro: str = "",
           period_label: str = "this week", feed: str = "energy") -> tuple[str, str]:
    issue_date = issue_date or date.today()
    subject = f"{feed_title} | week of {issue_date:%B %-d, %Y}"
    lines = [f"# {feed_title}", f"*Week of {issue_date:%B %-d, %Y}*", ""]
    if intro:
        lines += [intro, ""]
    munis = sorted({_get(f, "municipality") for f in findings if _get(f, "municipality")})
    lines += [f"**{len(findings)} items from {len(munis)} municipalities {period_label}.**", ""]
    if not findings:
        lines += ["No new council items matched this feed this week. We checked the published agendas "
                  "and minutes of every monitored council.", ""]
    sections = SECTIONS_BY_FEED.get(feed, SECTIONS)
    known = {k for k, _ in sections}
    findings = list(findings)
    # never drop an item silently: unknown categories go under the last section
    fallback = sections[-1][0]
    cat = {id(f): (_get(f, "category") if _get(f, "category") in known else fallback) for f in findings}
    used = set()
    if feed in SECTIONS_BY_FEED:
        big = sorted([f for f in findings if _units(f) >= LARGEST_MIN_UNITS], key=_units, reverse=True)
        if big:
            lines += ["## Largest projects", ""]
            for f in big:
                lines += _item(f)
                used.add(id(f))
    for key, label in sections:
        group = sorted([f for f in findings if cat[id(f)] == key and id(f) not in used], key=_units, reverse=True)
        if not group:
            continue
        lines += [f"## {label}", ""]
        for f in group:
            lines += _item(f)
    lines += ["---",
              "*Council Radar reads public council and committee documents with AI and summarizes "
              "them. Always confirm details in the linked source before relying on them.*"]
    return subject, "\n".join(lines)
