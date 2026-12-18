"""Deliver an issue through Buttondown (which also handles Stripe billing and unsubscribes).

Buttondown is the source of truth for who gets the issue once BUTTONDOWN_API_KEY exists
(see ops/buttondown_migration.md). Audiences are tags:
  active       paying subscribers
  trial-1      trial readers due their first issue
  trial-2      trial readers due their second (last) issue
  trial-ended  finished trials (never emailed by this module)
Those are the energy edition's tags. Other editions use the same four with a prefix: housing-active,
housing-trial-1, datacentres-active and so on (EDITIONS below), so one person can be on several editions.
Issues are never placed in Buttondown's public web archive: they are the paid product.
Each audience gets its own email, filtered by tag, so trial readers see "trial issue N of 2"
and everyone gets the CASL footer. No subscriber data is ever written to this (public) repo.
"""
from __future__ import annotations

import re
from pathlib import Path

import requests

from . import config

API_ROOT = "https://api.buttondown.com/v1"
API = f"{API_ROOT}/emails"
# Pin the API version so behaviour doesn't change under us (docs.buttondown.com/api-versioning).
API_VERSION = "2026-11-10"

TAG_ACTIVE = "active"
TAG_TRIALS = ("trial-1", "trial-2")
TAG_TRIAL_ENDED = "trial-ended"

# Same links and wording as ops/weekly_task.md (prices, Stripe links and the CASL footer are Huxley's;
# change them there and here together, only on his say-so).
STRIPE_FOUNDING = "https://buy.stripe.com/eVqaEZ3ZGbwjc1Qdm38Vi00"
STRIPE_TEAM = "https://buy.stripe.com/4gM8wRfIo9ob4zobdV8Vi01"
EDITIONS = {
    "energy": {"prefix": "", "founding": STRIPE_FOUNDING, "team": STRIPE_TEAM},
    "housing": {"prefix": "housing-",
                "founding": "https://buy.stripe.com/eVqeVfcwceIv5Ds4Px8Vi02?client_reference_id=housing",
                "team": "https://buy.stripe.com/4gM00l67O6bZ5DschZ8Vi03?client_reference_id=housing"},
    "datacentres": {"prefix": "datacentres-",  # shares the Energy product, tagged (ops/stripe.md)
                    "founding": f"{STRIPE_FOUNDING}?client_reference_id=datacentres",
                    "team": f"{STRIPE_TEAM}?client_reference_id=datacentres"},
}
TEST_INBOX = "councilradaron@gmail.com"  # the only address send_test() can reach
BILLING_PORTAL = "https://billing.stripe.com/p/login/eVqaEZ3ZGbwjc1Qdm38Vi00"


def _link(url: str) -> str:
    """Buttondown's HTML version leaves bare URLs as plain text (seen in the 2026-12-18 test), so link them."""
    return f"[{url}]({url})"


FOOTER = (f"Manage or cancel your subscription: {_link(BILLING_PORTAL)} · Council Radar, 230 Regina Street North, "
          "Waterloo, ON · Reply 'unsubscribe' to stop these emails.")


def trial_line(n: int, feed: str = "energy") -> str:
    ed = EDITIONS[feed]
    return (f"This is trial issue {n} of 2. To keep getting it: {_link(ed['founding'])} ($59/month founding rate) "
            f"or {_link(ed['team'])} (team of 5, $249/month).")


def audience_tags(feed: str = "energy") -> list[str]:
    """The tags that receive an edition: paying readers, then each trial step."""
    return [EDITIONS[feed]["prefix"] + t for t in (TAG_ACTIVE, *TAG_TRIALS)]


def _headers(sending: bool = False) -> dict:
    h = {"Authorization": f"Token {config.BUTTONDOWN_API_KEY}", "X-API-Version": API_VERSION}
    if sending:
        # Required (API 2026-04-01+) the first time a key creates an email with status about_to_send.
        h["X-Buttondown-Live-Dangerously"] = "true"
    return h


def _need_key():
    if not config.BUTTONDOWN_API_KEY:
        raise RuntimeError("BUTTONDOWN_API_KEY is not set")


def tag_filter(tag_id: str) -> dict:
    """Buttondown FilterGroup selecting subscribers who have the tag (filters take the tag ID, not its name)."""
    return {"filters": [{"field": "subscriber.tags", "operator": "contains", "value": tag_id}],
            "groups": [], "predicate": "and"}


def send(subject: str, body_markdown: str, mode: str | None = None, session=None, filters: dict | None = None) -> dict:
    """mode="draft" creates a draft to review in Buttondown; mode="send" sends to subscribers."""
    _need_key()
    mode = mode or config.DELIVERY_MODE
    payload = {"subject": subject, "body": body_markdown, "archival_mode": "disabled",
               "status": "about_to_send" if mode == "send" else "draft"}
    if filters:
        payload["filters"] = filters
    s = session or requests
    r = s.post(API, json=payload, timeout=60, headers=_headers(sending=mode == "send"))
    if r.status_code >= 400:
        raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:500]}")
    return r.json()


def tag_ids(session=None) -> dict[str, str]:
    """Map tag name -> tag ID for the newsletter's tags."""
    _need_key()
    s = session or requests
    out, url = {}, f"{API_ROOT}/tags"
    while url:
        r = s.get(url, timeout=60, headers=_headers())
        if r.status_code >= 400:
            raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:500]}")
        data = r.json()
        out.update({t["name"]: t["id"] for t in data.get("results", [])})
        url = data.get("next")
    return out


def issue_from_markdown(path: Path) -> tuple[str, str]:
    """Subject and body of an issue rendered by `radar render` (data/issues/<date>-<feed>.md)."""
    body = Path(path).read_text()
    title = re.search(r"^# (.+)$", body, re.M)
    week = re.search(r"^\*Week of (.+?)\*$", body, re.M)
    if not (title and week):
        raise ValueError(f"{path} doesn't look like a rendered issue (no '# title' / '*Week of ...*' lines)")
    return f"{title.group(1).strip()} | week of {week.group(1).strip()}", body


def plan_weekly(subject: str, body: str, feed: str = "energy") -> list[dict]:
    """One email per audience: paying subscribers, then each trial step."""
    active, *trials = audience_tags(feed)
    plan = [{"tag": active, "subject": subject, "body": f"{body.rstrip()}\n\n{FOOTER}\n"}]
    for n, tag in enumerate(trials, start=1):
        plan.append({"tag": tag, "subject": subject,
                     "body": f"{body.rstrip()}\n\n{trial_line(n, feed)}\n\n{FOOTER}\n"})
    return plan


def _tag_names(sub: dict) -> list[str]:
    return [t["name"] if isinstance(t, dict) else t for t in sub.get("tags") or []]


def readers_with_tag(tag: str, session=None) -> list[dict]:
    """Subscribers carrying the tag. Re-checks each one, in case the API ignores or reinterprets ?tag=."""
    _need_key()
    s = session or requests
    subs, url, params = [], f"{API_ROOT}/subscribers", {"tag": tag}
    while url:
        r = s.get(url, params=params, timeout=60, headers=_headers())
        if r.status_code >= 400:
            raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:500]}")
        data = r.json()
        subs += data.get("results", [])
        url, params = data.get("next"), None
    return [x for x in subs if tag in _tag_names(x)]


def send_weekly(subject: str, body: str, mode: str | None = None, session=None, feed: str = "energy",
                already: list[dict] | None = None, on_result=None) -> list[dict]:
    """Send (or draft) the issue to every audience that has readers. Returns one result per audience.

    `already` holds results from an interrupted run: audiences with an email ID there are not sent again.
    `on_result(results)` is called after each audience, so the caller can save progress.
    """
    ids = tag_ids(session)
    done = {r["tag"]: r for r in already or [] if r.get("id")}
    results = []
    for item in plan_weekly(subject, body, feed):
        tag = item["tag"]
        tid = ids.get(tag)
        if tag in done:
            results.append(done[tag])
        elif not tid:
            results.append({"tag": tag, "skipped": "tag does not exist yet"})
        elif not (n := len(readers_with_tag(tag, session))):
            results.append({"tag": tag, "skipped": "no readers"})
        else:
            res = send(item["subject"], item["body"], mode=mode, session=session, filters=tag_filter(tid))
            results.append({"tag": tag, "id": res.get("id"), "status": res.get("status"), "readers": n})
        if on_result:
            on_result(results)
    return results


def advance_trials(session=None, feed: str = "energy") -> list[str]:
    """After a real send: trial-2 -> trial-ended, then trial-1 -> trial-2. Returns the changes made.

    Order matters (trial-2 first) so nobody moves two steps in one run. Buttondown's docs say PATCH replaces
    tags (docs.buttondown.com/tags); we still check the response and stop if the old tag is there, because
    otherwise that reader would get two emails next week.
    """
    _need_key()
    s = session or requests
    _, t1, t2 = audience_tags(feed)
    changes = []
    for old, new in ((t2, EDITIONS[feed]["prefix"] + TAG_TRIAL_ENDED), (t1, t2)):
        for sub in readers_with_tag(old, session):
            tags = [t for t in _tag_names(sub) if t != old] + [new]
            r = s.patch(f"{API_ROOT}/subscribers/{sub['id']}", json={"tags": tags}, timeout=60, headers=_headers())
            if r.status_code >= 400:
                raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:500]}")
            if old in _tag_names(r.json()):
                raise RuntimeError(f"PATCH merged tags instead of replacing them (subscriber {sub['id']}); "
                                   "fix advance_trials before the next send")
            changes.append(f"{sub['id']}: {old} -> {new}")
    return changes


def setup_tags(session=None) -> dict:
    """Create every edition's tags that don't exist yet. On a plan without tags Buttondown answers
    feature_disabled: report it and stop (upgrading is a spending decision for Huxley)."""
    s = session or requests
    have, created = tag_ids(session), []
    for feed in EDITIONS:
        for tag in (*audience_tags(feed), EDITIONS[feed]["prefix"] + TAG_TRIAL_ENDED):
            if tag in have:
                continue
            r = s.post(f"{API_ROOT}/tags", json={"name": tag, "color": "#14284B", "subscriber_editable": False},
                       timeout=60, headers=_headers())
            if r.status_code >= 400:
                if "feature_disabled" in r.text:
                    return {"created": created, "blocked": "feature_disabled"}
                raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:500]}")
            created.append(tag)
    return {"created": created, "existing": sorted(have)}


def send_test(subject: str, body: str, feed: str = "energy", session=None) -> dict:
    """Create a draft of the trial version of an issue and send that draft to our own inbox only."""
    item = plan_weekly(subject, body, feed)[1]
    draft = send("[TEST] " + item["subject"], item["body"], mode="draft", session=session)
    r = (session or requests).post(f"{API}/{draft['id']}/send-draft", json={"recipients": [TEST_INBOX]},
                                   timeout=60, headers=_headers())
    if r.status_code >= 400:
        raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:500]}")
    return {"feed": feed, "id": draft["id"], "sent_to": "business inbox"}


# How the newsletter introduces itself. Replies ("unsubscribe", questions) must reach the inbox the agents read,
# and the public archive page stays off because issues are the paid product.
NEWSLETTER = {"name": "Council Radar", "from_name": "Council Radar", "reply_to_address": TEST_INBOX,
              "archive_visibility": "disabled"}


def setup_newsletter(session=None) -> dict:
    """Apply NEWSLETTER to the account's newsletter. Refuses to guess if there is more than one."""
    _need_key()
    s = session or requests
    r = s.get(f"{API_ROOT}/newsletters", timeout=60, headers=_headers())
    if r.status_code >= 400:
        raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:200]}")
    found = r.json().get("results", [])
    if len(found) != 1:
        raise RuntimeError(f"expected one newsletter, found {len(found)}")
    r = s.patch(f"{API_ROOT}/newsletters/{found[0]['id']}", json=NEWSLETTER, timeout=60, headers=_headers())
    if r.status_code >= 400:
        raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:200]}")
    return {k: r.json().get(k) for k in NEWSLETTER}  # named fields only: the response also holds the API key


def account(session=None) -> list[dict]:
    """Newsletter settings that matter to us. Only named fields: the API response also contains the API key."""
    _need_key()
    r = (session or requests).get(f"{API_ROOT}/newsletters", timeout=60, headers=_headers())
    if r.status_code >= 400:
        raise RuntimeError(f"Buttondown error {r.status_code}: {r.text[:200]}")
    keep = ("username", "enabled_features", *NEWSLETTER)
    return [{k: n.get(k) for k in keep} for n in r.json().get("results", [])]
