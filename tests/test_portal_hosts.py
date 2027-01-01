"""Custom eScribe portal hosts (2027-01-01): Burlington, York Region, Pelham and others don't live at pub-<slug>."""
from pathlib import Path

import yaml

from radar import escribe
from radar import __main__ as cli

ROOT = Path(__file__).resolve().parent.parent


def test_base_url_uses_registered_host_and_defaults_to_pub(monkeypatch):
    monkeypatch.setattr(escribe, "HOSTS", {})
    escribe.register_hosts([{"slug": "burlington", "host": "https://BurlingtonPublishing.escribemeetings.com/"},
                            {"slug": "ottawa"}])
    assert escribe.base_url("burlington") == "https://burlingtonpublishing.escribemeetings.com"
    assert escribe.base_url("ottawa") == "https://pub-ottawa.escribemeetings.com"


def test_calendar_links_resolve_against_the_custom_host(monkeypatch):
    monkeypatch.setattr(escribe, "HOSTS", {"yorkregion": "yorkpublishing.escribemeetings.com"})
    payload = {"d": [{"ID": "958b7dc0-63a8-4daf-ac59-860d39cc0321", "MeetingName": "Regional Council",
                      "StartDate": "2026/11/26 09:00:00", "Url": "Meeting.aspx?Id=958b7dc0-63a8-4daf-ac59-860d39cc0321"}]}
    [m] = escribe.parse_calendar_json(payload, "yorkregion")
    assert m.url.startswith("https://yorkpublishing.escribemeetings.com/Meeting.aspx?Id=958b7dc0")


def test_slug_from_url_handles_custom_and_pub_hosts(monkeypatch):
    monkeypatch.setattr(escribe, "HOSTS", {"pelham": "pelham-pub.escribemeetings.com"})
    assert escribe.slug_from_url("https://pelham-pub.escribemeetings.com/filestream.ashx?DocumentId=1") == "pelham"
    assert escribe.slug_from_url("https://pub-milton.escribemeetings.com/Meeting.aspx?Id=x") == "milton"
    assert escribe.slug_from_url("https://example.com/x") == ""


def test_load_municipalities_registers_hosts_and_slugs_stay_unique(monkeypatch):
    monkeypatch.setattr(escribe, "HOSTS", {})
    munis = cli.load_municipalities()
    slugs = [m["slug"] for m in munis]
    assert len(slugs) == len(set(slugs))
    assert escribe.base_url("burlington") == "https://burlingtonpublishing.escribemeetings.com"
    assert escribe.base_url("yorkregion") == "https://yorkpublishing.escribemeetings.com"
    # every host is an eScribe host, so the same parser and robots.txt check apply
    for m in munis:
        if m.get("host"):
            assert m["host"].endswith(".escribemeetings.com"), m


def test_tecumseh_moved_off_the_civicweb_list():
    survey = {r["name"] for r in yaml.safe_load((ROOT / "data" / "platform_survey.yaml").read_text())}
    assert "Town of Tecumseh" not in survey
    assert "Town of Tecumseh" in {m["name"] for m in cli.load_municipalities()}


def test_followups_due_maps_custom_host_urls_to_the_council(tmp_path):
    from tools import followups_due
    (tmp_path / "municipalities.yaml").write_text(
        "- name: City of Burlington\n  platform: escribe\n  slug: burlington\n  host: burlingtonpublishing.escribemeetings.com\n")
    hosts = followups_due.portal_hosts(tmp_path)
    assert followups_due.url_slug("https://burlingtonpublishing.escribemeetings.com/Meeting.aspx?Id=1", hosts) == "burlington"
    assert followups_due.url_slug("https://pub-barrie.escribemeetings.com/Meeting.aspx?Id=1", hosts) == "barrie"
    assert followups_due.url_slug("https://getcouncilradar.ca/brief.html", hosts) == ""
