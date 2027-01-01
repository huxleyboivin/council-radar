import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from radar import analyze, digest, escribe, prefilter, store
from radar import __main__ as cli

CAL = {"d": [{
    "ID": "6F1A2B3C-0000-4000-8000-1234567890AB",
    "MeetingName": "Council Meeting",
    "StartDate": "2026/11/24 18:00:00",
    "Url": "Meeting.aspx?Id=6f1a2b3c-0000-4000-8000-1234567890ab&Agenda=Agenda&lang=English",
    "MeetingDocumentLink": [{"Type": "Agenda", "Format": "PDF", "Title": "Agenda",
                             "Url": "FileStream.ashx?DocumentId=4411"}],
}]}

PORTAL = """<html><body><div class="meeting-item"><h3>Council Meeting</h3>
<span>Monday, November 24, 2026</span>
<a href="Meeting.aspx?Id=6f1a2b3c-0000-4000-8000-1234567890ab&Agenda=Agenda&lang=English">Council Meeting</a>
</div></body></html>"""

AGENDA = """<html><body><h1>Council Agenda</h1>
<p>8.1 Request for Municipal Support Confirmation - Battery Energy Storage System, 123 Concession Rd</p>
<a href="FileStream.ashx?DocumentId=4412">Staff Report PW-2026-14 Municipal Support Confirmation BESS</a>
<a href="filestream.ashx?DocumentId=4412">duplicate</a>
<a href="FileStream.ashx?DocumentId=4413">Minutes of previous meeting</a>
<script>var x=1</script></body></html>"""

REPORT_TEXT = ("Staff Report PW-2026-14. Subject: Request for Municipal Support Confirmation. "
               "Acme Storage Inc. requests a Municipal Support Confirmation for a 50 MW battery energy "
               "storage system (BESS) at 123 Concession Rd for the IESO LT2 Window 2 procurement. "
               "Staff recommend that Council defer the request until a protocol is adopted.")


def test_parse_calendar_json():
    ms = escribe.parse_calendar_json(CAL, "examplecounty")
    assert len(ms) == 1
    m = ms[0]
    assert m.meeting_id == "6f1a2b3c-0000-4000-8000-1234567890ab"
    assert m.start == datetime(2026, 11, 24, 18, 0)
    assert m.url.startswith("https://pub-examplecounty.escribemeetings.com/Meeting.aspx")
    assert m.docs[0].doc_id == "4411"


def test_calendar_html_pages_and_bot_gate():
    cal = {"d": [{"ID": "6f1a2b3c-0000-4000-8000-1234567890ab", "MeetingName": "Council",
                  "StartDate": "2026/11/24 18:00:00", "HasAgenda": True, "MeetingDocumentLink": [
                      {"Type": "Agenda", "Url": "/FileStream.ashx?DocumentId=1"},
                      {"Type": "Agenda", "Url": "/Meeting.aspx?Id=6f1a2b3c-0000-4000-8000-1234567890ab&Agenda=Agenda&lang=English"},
                      {"Type": "PostMinutes", "Url": "/Meeting.aspx?Id=6f1a2b3c-0000-4000-8000-1234567890ab&Agenda=PostMinutes&lang=English"}]}]}
    m = escribe.parse_calendar_json(cal, "x")[0]
    assert [k for k, _ in m.html_pages] == ["Agenda", "PostMinutes"]
    blocked = SimpleNamespace(status_code=403, headers={"Server": "cloudflare"}, text="<title>Verifying you are human</title>")
    assert escribe.is_challenge(blocked)
    assert not escribe.is_challenge(SimpleNamespace(status_code=200, headers={}, text="ok"))


def test_parse_portal_html_fallback():
    ms = escribe.parse_portal_html(PORTAL, "examplecounty")
    assert len(ms) == 1 and ms[0].start == datetime(2026, 11, 24)


def test_parse_meeting_page_dedupes_and_strips_scripts():
    text, docs = escribe.parse_meeting_page(AGENDA, "examplecounty")
    assert [d.doc_id for d in docs] == ["4412", "4413"]
    assert "Battery Energy Storage" in text and "var x" not in text


def test_parse_date_variants():
    assert escribe.parse_date("/Date(1795545600000)/").year == 2026
    assert escribe.parse_date("2026-11-24T18:00:00") == datetime(2026, 11, 24, 18)
    assert escribe.parse_date("nonsense") is None


def test_prefilter_matches_energy_only():
    feed = prefilter.load_feeds()["energy"]
    hits, ex = prefilter.excerpt(REPORT_TEXT, feed)
    assert hits >= 3 and "BESS" in ex
    assert prefilter.excerpt("Road resurfacing tender for Main Street.", feed) == (0, "")


class FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.calls = 0
        self.messages = self

    def create(self, **kw):
        self.calls += 1
        return SimpleNamespace(content=[SimpleNamespace(text=self.payload)])


AI_JSON = json.dumps([{
    "category": "support_request", "headline": "Acme Storage seeks support for 50 MW BESS",
    "project": "123 Concession Rd", "proponent": "Acme Storage Inc.", "technology": "BESS",
    "capacity_mw": 50, "status": "recommended",
    "summary": "Staff recommend deferring Acme's request until a protocol is adopted.",
    "evidence": "Staff recommend that Council defer the request until a protocol is adopted.",
    "confidence": 0.9}, {"category": "made_up", "headline": "", "summary": ""}])


def test_analyze_read_cleans_output():
    feed = prefilter.load_feeds()["energy"]
    out = analyze.read(feed, REPORT_TEXT, {"doc_title": "t", "municipality": "m", "meeting_name": "n",
                                           "meeting_date": "2026-11-24", "url": "u"},
                       client=FakeClient("Here you go:\n" + AI_JSON))
    assert len(out) == 1 and out[0]["capacity_mw"] == 50.0 and out[0]["category"] == "support_request"


def test_digest_render():
    rows = [{"id": 1, "category": "support_request", "municipality": "Example County",
             "headline": "Acme seeks support", "status": "recommended", "meeting_name": "Council",
             "meeting_date": "2026-11-24", "technology": "BESS", "capacity_mw": 50.0,
             "proponent": "Acme", "summary": "S", "evidence": "E", "source_url": "https://x"}]
    subject, body = digest.render(rows, "Council Radar: Test", date(2026, 11, 16))
    assert "November 16, 2026" in subject
    assert "## New support requests" in body and "50 MW" in body and "[Read the source document](https://x)" in body


def test_digest_render_housing_sections_and_largest_first():
    base = {"status": "on_agenda", "meeting_name": "Council", "meeting_date": "2026-12-15",
            "summary": "S", "evidence": "E", "source_url": "https://x"}
    rows = [dict(base, category="zba", municipality="A", headline="small", units=40),
            dict(base, category="opa", municipality="B", headline="big", units=987),
            dict(base, category="dc_cip_incentive", municipality="C", headline="dc", units=None),
            dict(base, category="not_a_category", municipality="D", headline="odd")]
    _, body = digest.render(rows, "Council Radar: Housing", date(2026, 12, 14), feed="housing")
    assert "## Largest projects" in body and "987 units" in body
    assert body.index("B: big") < body.index("A: small")
    assert "## Zoning by-law amendments" in body and "## Development charges and incentives" in body
    assert "D: odd" in body  # unknown categories are never dropped


def test_slug_candidates():
    assert cli.slug_candidates("Haldimand (County)")[:3] == ["haldimand", "haldimand", "haldimandcounty"] or \
        "haldimandcounty" in cli.slug_candidates("Haldimand (County)")
    assert "greatersudbury" in cli.slug_candidates("Greater Sudbury (City)")
    assert "bluemountains" in cli.slug_candidates("The Blue Mountains (Town)")
    assert cli.display_name(*cli.parse_name_line("Minto (Town)")) == "Town of Minto"


def test_no_cost_mode_saves_excerpts_then_renders(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.config, "DB_PATH", tmp_path / "radar.db")
    monkeypatch.setattr(store.config, "DB_PATH", tmp_path / "radar.db")
    monkeypatch.setattr(cli.config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cli.config, "ANTHROPIC_API_KEY", "")
    monkeypatch.setattr(cli, "load_municipalities",
                        lambda: [{"name": "Example County", "platform": "escribe", "slug": "examplecounty"}])
    meeting = escribe.parse_calendar_json(CAL, "examplecounty")[0]
    monkeypatch.setattr(escribe, "list_meetings", lambda f, s, a, b: [meeting])
    monkeypatch.setattr(escribe, "iter_meeting_documents",
                        lambda f, slug, m: iter([("examplecounty:doc:4412", "Staff report", "https://r", REPORT_TEXT),
                                                 ("examplecounty:doc:9", "Roads", "https://x", "Road resurfacing.")]))
    assert cli.main(["run"]) == 0
    capsys.readouterr()
    assert cli.main(["pending", "--since", "0000-00-00"]) == 0
    pending = json.loads(capsys.readouterr().out)
    assert pending["count"] == 1 and pending["excerpts"][0]["municipality"] == "Example County"
    assert "BESS" in pending["excerpts"][0]["excerpt"]
    assert cli.main(["run"]) == 0  # unchanged document is not saved twice
    capsys.readouterr()
    cli.main(["pending", "--since", "0000-00-00"])
    assert json.loads(capsys.readouterr().out)["count"] == 1

    findings = tmp_path / "f.json"
    findings.write_text(json.dumps([{"category": "support_request", "municipality": "Example County",
                                     "headline": "Acme seeks support", "status": "recommended",
                                     "summary": "S", "source_url": "https://r"}]))
    assert cli.main(["render", "--findings", str(findings), "--mark-done"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert Path(out["path"]).read_text().count("Acme seeks support") == 1
    assert (tmp_path / "issues" / "last_issue.txt").exists()


def test_excerpts_saved_after_the_issue_are_read_next_week(tmp_path, monkeypatch, capsys):
    """The daily job can run later on issue day; what it saves then must still be pending."""
    monkeypatch.setattr(cli.config, "DATA_DIR", tmp_path)

    def save(day, name):
        d = tmp_path / "excerpts" / day
        d.mkdir(parents=True, exist_ok=True)
        (d / f"energy__{name}.json").write_text(json.dumps({"doc_key": name}))

    save("2026-01-04", "read")
    findings = tmp_path / "f.json"
    findings.write_text("[]")
    assert cli.main(["render", "--findings", str(findings), "--mark-done"]) == 0
    save(date.today().isoformat(), "late")
    capsys.readouterr()
    assert cli.main(["pending", "--feed", "energy"]) == 0
    assert [e["doc_key"] for e in json.loads(capsys.readouterr().out)["excerpts"]] == ["late"]


def test_run_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.config, "DB_PATH", tmp_path / "radar.db")
    monkeypatch.setattr(store.config, "DB_PATH", tmp_path / "radar.db")
    monkeypatch.setattr(cli.config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cli.config, "ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(cli, "load_municipalities",
                        lambda: [{"name": "Example County", "platform": "escribe", "slug": "examplecounty"}])
    meeting = escribe.parse_calendar_json(CAL, "examplecounty")[0]
    monkeypatch.setattr(escribe, "list_meetings", lambda f, s, a, b: [meeting])

    def fake_docs(f, slug, m):
        yield ("examplecounty:agenda:x", "Council agenda", "https://a", "Agenda item: municipal support confirmation BESS")
        yield ("examplecounty:doc:4412", "Staff report", "https://r", None)
    monkeypatch.setattr(escribe, "iter_meeting_documents", fake_docs)
    monkeypatch.setattr(escribe, "fetch_document_text", lambda f, d: REPORT_TEXT)
    fake = FakeClient(AI_JSON)
    monkeypatch.setattr(analyze, "_client", lambda: fake)

    assert cli.main(["run"]) == 0
    con = store.connect(tmp_path / "radar.db")
    rows = con.execute("SELECT * FROM findings").fetchall()
    assert len(rows) == 1  # same finding from agenda + report is deduplicated
    assert rows[0]["municipality"] == "Example County"
    calls_after_first = fake.calls
    assert cli.main(["run"]) == 0  # second run: report unchanged, nothing re-read
    assert fake.calls == calls_after_first  # agenda re-fetched but unchanged, so no new AI read


def test_tracker_delays_live_findings_and_hides_signals(tmp_path, monkeypatch):
    import json
    from datetime import date
    from radar import config, tracker
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    (tmp_path / "issues").mkdir()
    live = [
        {"category": "support_granted", "municipality": "Town A", "headline": "Old grant", "meeting_date": "2026-10-01"},
        {"category": "support_granted", "municipality": "Town B", "headline": "Fresh grant", "meeting_date": "2026-11-12"},
        {"category": "delegation", "municipality": "Town C", "headline": "Early signal", "meeting_date": "2026-09-01"},
    ]
    (tmp_path / "issues" / "2026-11-16-energy-findings.json").write_text(json.dumps(live))
    heads = {i["headline"] for i in tracker.collect_items(date(2026, 11, 16))}
    assert "Old grant" in heads
    assert "Fresh grant" not in heads      # subscribers get it first
    assert "Early signal" not in heads     # signals stay subscriber-only


def test_prefilter_catches_common_bess_and_solar_phrasings():
    feed = prefilter.load_feeds()["energy"]
    for text in ("consent for a lease of 22 years to facilitate a battery storage facility",
                 "a proposed battery facility on agricultural lands",
                 "ground-mounted solar array on the property",
                 "construction of wind turbines"):
        assert prefilter.excerpt(text, feed)[0] >= 1, text
    for text in ("Museum Storage Lease Agreement", "bicycle storage and waste enclosure",
                 "replace the smoke detector battery"):
        assert prefilter.excerpt(text, feed) == (0, ""), text


def test_council_lookup_counts_subscriber_items_without_revealing_them(tmp_path, monkeypatch):
    import json
    from datetime import date
    from radar import config, tracker
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "none.db")
    (tmp_path / "issues").mkdir()
    (tmp_path / "ontario_municipalities.txt").write_text("# header\nHaldimand (County)\nMinto (Town)\n")
    live = [
        {"category": "support_granted", "municipality": "Haldimand County", "headline": "Public grant", "meeting_date": "2026-10-01"},
        {"category": "zoning_bylaw", "municipality": "Haldimand County", "headline": "Secret lease hearing", "meeting_date": "2026-11-12"},
    ]
    (tmp_path / "issues" / "2026-11-16-energy-findings.json").write_text(json.dumps(live))
    today = date(2026, 11, 16)
    data = tracker.council_index(tracker.collect_items(today), today)
    blob = json.dumps(data)
    assert "Secret lease hearing" not in blob          # subscriber items are counted, never shown
    hald = next(c for c in data["councils"] if c["n"] == "Haldimand County")
    assert hald["l"] == 1
    assert any(i[2] == "Public grant" for i in hald["i"])
    assert any(c["n"] == "Town of Minto" and not c.get("c") for c in data["councils"])


def test_council_lookup_includes_published_sample_signals():
    from datetime import date
    from radar import tracker
    today = date(2026, 11, 18)
    data = tracker.council_index(tracker.collect_items(today), today)
    wellesley = next(c for c in data["councils"] if c["n"] == "Township of Wellesley")
    assert any(i[0] == "delegation" for i in wellesley.get("i", []))
    assert not wellesley.get("l")  # a published signal is never counted as subscriber-only


def test_calendar_feeds_are_valid_and_never_reveal_findings(tmp_path):
    import json
    from datetime import date
    from radar import config, tracker
    n = tracker.write_calendars(date(2026, 11, 19), tmp_path)
    assert n == len(tracker.coverage())
    flagged = tracker.flagged_meetings()
    headlines = []
    for f in sorted((config.DATA_DIR / "issues").glob("*-findings.json")):
        headlines += [it["headline"] for it in json.loads(f.read_text()) if it.get("headline")]
    for ics in tmp_path.glob("*.ics"):
        raw = ics.read_bytes()
        text = raw.decode("utf-8")
        assert text.startswith("BEGIN:VCALENDAR\r\n") and text.endswith("END:VCALENDAR\r\n")
        assert all(len(line) <= 75 for line in raw.split(b"\r\n"))
        unfolded = text.replace("\r\n ", "")
        assert not any(h in unfolded for h in headlines)
        for block in unfolded.split("BEGIN:VEVENT")[1:]:
            uid = block.split("UID:")[1].split("@")[0].lower()
            assert ("SUMMARY:⚡" in block) == (uid in flagged)
    assert tracker.council_slug("Township of Wellesley") == "township-of-wellesley"


def test_by_hand_calculator_totals_match_council_counts():
    from datetime import date
    from radar import tracker
    today = date(2026, 11, 19)
    data = tracker.council_index(tracker.collect_items(today), today)
    month = data["meta"]["month"]
    assert month["meetings"] == sum(c.get("k", 0) for c in data["councils"])
    assert month["documents"] == sum(c.get("r", 0) for c in data["councils"])
    assert all(c.get("c") for c in data["councils"] if c.get("k"))  # only councils we read


def test_council_pages_are_written_linked_and_never_reveal_findings(tmp_path):
    import json
    from datetime import date
    from radar import config, council_pages, tracker
    today = date(2026, 11, 19)
    index = tracker.council_index(tracker.collect_items(today), today)
    paths = council_pages.write(index, today, tracker.council_slug, tracker._when, tracker._meeting_rank, tmp_path)
    covered = tracker.coverage()
    assert paths[0] == "councils/" and len(paths) - 1 >= len(covered)
    for name in covered:
        assert (tmp_path / tracker.council_slug(name) / "index.html").exists()
    headlines = []
    for f in sorted((config.DATA_DIR / "issues").glob("*-findings.json")):
        headlines += [it["headline"] for it in json.loads(f.read_text()) if it.get("headline")]
    public = {i[2] for c in index["councils"] for i in c.get("i", [])}
    secret = [h for h in headlines if h not in public]
    for page in tmp_path.rglob("index.html"):
        text = page.read_text()
        assert not any(h in text for h in secret)
        assert 'rel="canonical"' in text and "start.js" in text
    hald = (tmp_path / "haldimand-county" / "index.html").read_text()
    assert 'data-councils="Haldimand County"' in hald and "cal/haldimand-county.ics" in hald


def test_share_cards_exist_for_every_page_that_points_to_one(tmp_path):
    import re
    from datetime import date
    from PIL import Image
    from radar import config, council_pages, og_images, tracker
    today = date(2026, 11, 19)
    index = tracker.council_index(tracker.collect_items(today), today)
    pages = tmp_path / "councils"
    council_pages.write(index, today, tracker.council_slug, tracker._when, tracker._meeting_rank, pages)
    og = tmp_path / "og"
    n = og_images.write_all(index, council_pages._upcoming(config.DB_PATH, today, tracker._meeting_rank),
                            tracker.council_slug, tracker._when, og)
    assert n >= 5 + len(tracker.coverage())
    with Image.open(og / "councils" / "haldimand-county.png") as im:
        assert im.size == (1200, 630)
    base = "https://huxleyboivin.github.io/council-radar/og/"
    site_pages = [p for p in (config.ROOT / "site").glob("*.html") if p.name in ("index.html", "brief.html", "sample.html", "tracker.html")]
    for page in list(pages.rglob("index.html")) + site_pages:
        m = re.search(r'og:image" content="([^"]+)"', page.read_text())
        assert m, page
        assert m.group(1).startswith((base, config.SITE_URL + "og/")), m.group(1)
        assert (og / m.group(1).split("/og/", 1)[1]).exists(), m.group(1)


def test_guides_are_written_sourced_and_linked(tmp_path):
    import re
    from datetime import date
    from radar import guides, tracker
    today = date(2026, 11, 20)
    index = tracker.council_index(tracker.collect_items(today), today)
    with_pages = {c["n"]: tracker.council_slug(c["n"]) for c in index["councils"] if c.get("c") or c.get("i")}
    items = tracker.collect_items(today)
    paths = guides.write(today, with_pages, tmp_path, items=items)
    assert paths[0] == "guides/" and len(paths) == 1 + len(guides.PAGES)
    decisions = (tmp_path / "council-decisions" / "index.html").read_text()
    assert decisions.count("<li>") == len([i for i in items if i.get("meeting_date")])  # every public decision listed
    for slug, fn, *_ in guides.PAGES:
        if fn is None:
            continue
        html = (tmp_path / slug / "index.html").read_text()
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        assert len(title.replace("&amp;", "&")) <= 70, title
        assert html.count('rel="nofollow">[source]</a>') >= 3, slug  # every guide cites its facts
        assert '"@type": "FAQPage"' in html and 'rel="canonical"' in html
        for href in re.findall(r'href="\.\./\.\./councils/([^/"]+)/"', html):
            assert href in with_pages.values(), href  # only link council pages that exist
    w1 = (tmp_path / "lt2-window-1-results" / "index.html").read_text()
    assert "Simcoe Battery Project" in w1 and "Dunns Valley Solar" in w1


def test_local_guides_link_both_ways():
    from radar import council_pages, guides
    slugs = {s for s, *_ in guides.PAGES}
    for name, (slug, _) in council_pages.LOCAL_GUIDES.items():
        assert slug in slugs, slug  # every council page points at a guide that exists
        assert f'guides/{slug}/' in council_pages.how_support_works(name, "../../", True, 0)
    assert council_pages.how_support_works("City of Ottawa", "../../", True, 0).count("Local project") == 0


def test_council_page_titles_fit_and_match_meeting_searches():
    from radar import council_pages
    for name in ("Haldimand County", "Municipality of Southwest Middlesex", "Township of Adelaide Metcalfe", "City of Ottawa"):
        t = council_pages.page_title(name)
        assert len(t) <= council_pages.TITLE_MAX and "council" in t.lower() and "meetings" in t, t
    sn = council_pages.search_name
    assert sn("City of Ottawa") == "Ottawa City Council"
    assert sn("County of Oxford") == "Oxford County Council"
    assert sn("Haldimand County") == "Haldimand County Council"
    assert sn("Region of Peel") == "Peel Region Council"
    assert sn("Region of Waterloo") == "Region of Waterloo Council"
    assert sn("Town of Whitby") == "Whitby Council"


def test_custom_domain_switch(tmp_path, monkeypatch):
    from radar import config
    site = tmp_path / "site"
    site.mkdir()
    monkeypatch.setattr(config, "ROOT", tmp_path)
    assert config._site_url() in (config.GITHUB_PAGES_URL, __import__("os").environ.get("RADAR_SITE_URL", config.GITHUB_PAGES_URL))
    (site / "CNAME").write_text("councilradar.ca\n")
    assert config._site_url() == "https://councilradar.ca/"


def test_analytics_tag_on_every_kind_of_page(tmp_path):
    from radar import config, council_pages
    snippet = config.analytics_snippet()
    assert config.ANALYTICS_TAG in snippet and "generate_lead" in snippet
    page = council_pages._shell("t", "d", "https://example.com/", "../", "<main></main>")
    assert snippet in page
    for f in ("index.html", "sample.html", "brief.html"):
        assert (config.ROOT / "site" / f).read_text().count(config.ANALYTICS_TAG) == 1, f



# --- housing beta feed (collect-only) ---

def test_housing_feed_is_live():
    feeds = prefilter.load_feeds()
    h = feeds["housing"]
    assert h.enabled          # launched 2026-11-24 (Huxley)
    assert {"energy", "housing"} <= {k for k, f in feeds.items() if f.enabled}


def test_housing_feed_matches_planning_items_only():
    feeds = prefilter.load_feeds()
    feed = feeds["housing"]
    assert "zba" in feed.categories and "opa" in feed.categories
    for text in ("Recommendation Report: Official Plan Amendment and Zoning By-law Amendment, 120 Main St",
                 "Draft Plan of Subdivision 26T-24001 (Mattamy Homes), 312 units",
                 "Site Plan Approval for a 14-storey mixed-use building",
                 "Request for Council endorsement of a Minister's Zoning Order for 45 Elm Road",
                 "Development Charges By-law update and background study",
                 "Implementation of Bill 185, Cutting Red Tape, Building More Homes Act",
                 "Building Faster Fund allocation and 2031 housing target progress",
                 "appeal to the Ontario Land Tribunal regarding the decision",
                 "Minor Variance A-12/26 to permit an apartment building of 86 units"):
        assert prefilter.excerpt(text, feed)[0] >= 1, text
    for text in ("Minor variance to permit a rear deck 1.2 m from the lot line",
                 "Road resurfacing tender for Main Street.",
                 "CIP: Council Information Package, November 2026",
                 "battery energy storage system support resolution"):
        assert prefilter.excerpt(text, feed) == (0, ""), text
    # the energy feed is untouched by the new block
    assert prefilter.excerpt("Draft Plan of Subdivision 26T-24001", feeds["energy"]) == (0, "")


def test_housing_page_is_live_and_tagged():
    from radar import config
    page = (config.ROOT / "site" / "housing.html").read_text()
    assert page.count(config.ANALYTICS_TAG) == 1
    assert page.count("client_reference_id=housing") >= 2      # founding + team links are tagged
    assert "not yet on sale" not in page
    assert 'href="housing.html"' in (config.ROOT / "site" / "index.html").read_text()


def test_housing_page_uses_housing_stripe_product():
    from radar import config
    page = (config.ROOT / "site" / "housing.html").read_text()
    assert "buy.stripe.com/eVqeVfcwceIv5Ds4Px8Vi02" in page and "buy.stripe.com/4gM00l67O6bZ5DschZ8Vi03" in page
    assert "eVqaEZ3ZGbwjc1Qdm38Vi00?client_reference_id" not in page   # not the energy links


def test_olt_guide_lists_sourced_agenda_items(tmp_path):
    from datetime import date
    from radar import guides
    paths = guides.write(date(2026, 11, 25), {"City of Ottawa": "city-of-ottawa"}, tmp_path)
    assert "guides/ontario-land-tribunal-council-agendas/" in paths
    html = (tmp_path / "ontario-land-tribunal-council-agendas" / "index.html").read_text()
    assert "2175 Prince of Wales Drive" in html and "NYX Tannery" in html
    assert "White Church" in html and "OLT-26-001056" in html
    assert "Free%20trial%20issue%20-%20Housing" in html and "housing.html" in html
    for _, _, _, key in guides.OLT_MATTERS + [(None, None, None, k) for *_, k in guides.OLT_DEFERENCE]:
        assert guides.S[key][1].startswith("https://") and guides.S[key][1] in html.replace("&amp;", "&")


def test_dc_guide_lists_sourced_agenda_items(tmp_path):
    from datetime import date
    from radar import guides
    paths = guides.write(date(2026, 11, 26), {"City of Cambridge": "city-of-cambridge"}, tmp_path)
    assert "guides/development-charges-council-agendas/" in paths
    html = (tmp_path / "development-charges-council-agendas" / "index.html").read_text()
    assert "3.2%" in html and "Temporary Sales Offices" in html and "councils/city-of-cambridge/" in html
    assert "Free%20trial%20issue%20-%20Housing" in html and "FAQPage" in html
    for *_, key in guides.DC_ITEMS:
        assert guides.S[key][1].startswith("https://") and guides.S[key][1] in html.replace("&amp;", "&")


# --- housing front door (web designer, 2026-11-25) ---

def _housing_builder():
    import importlib.util
    from radar import config
    spec = importlib.util.spec_from_file_location("build_housing_html", config.ROOT / "samples" / "build_housing_html.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_housing_notice_sign_comes_from_the_sample():
    from radar import config
    b = _housing_builder()
    md = (config.ROOT / "samples" / "housing-sample.md").read_text()
    projects = b.largest_projects(md)
    assert projects and all(p["units"] and p["url"].startswith("https://") for p in projects)
    for p in projects:   # every number on the sign is in the sample text
        assert f'{p["units"]}-unit' in md and p["council"] in md
    html = b.notice_sign(projects, "November 23, 2026")
    assert html.count('role="tabpanel"') == len(projects) and "Development proposal" in html


def test_housing_activity_counts_distinct_meetings_in_window(tmp_path):
    import json
    from datetime import date
    b = _housing_builder()
    day = tmp_path / "2026-11-25"
    day.mkdir()
    docs = [("barrie_agenda_1", "City of Barrie", "2026-11-25", "Affordability Committee"),
            ("barrie_addendum_1", "City of Barrie", "2026-11-25", "Affordability Committee"),   # same meeting
            ("barrie_agenda_2", "City of Barrie", "2026-12-02", "City Council"),
            ("barrie_agenda_old", "City of Barrie", "2026-09-01", "City Council")]               # outside window
    for key, muni, when, name in docs:
        (day / f"housing__{key}.json").write_text(json.dumps({"feed": "housing", "municipality": muni, "meeting_date": when, "meeting_name": name}))
    (day / "energy__barrie_agenda_9.json").write_text(json.dumps({"feed": "energy", "municipality": "City of Barrie", "meeting_date": "2026-11-25", "meeting_name": "X"}))
    act = b.housing_activity(date(2026, 11, 25), tmp_path)
    assert act == {"City of Barrie": [["2026-12-02", "City Council"], ["2026-11-25", "Affordability Committee"]]}


def test_housing_page_front_door():
    from radar import config
    page = (config.ROOT / "site" / "housing.html").read_text()
    assert page.count(config.ANALYTICS_TAG) == 1
    assert 'class="hs-sign"' in page and 'id="hs-find"' in page and 'id="housing-data"' in page
    assert page.count('<script src="start.js">') == 1 and 'window.CRStart={edition:"housing"}' in page
    assert page.count('data-edition="housing"') >= 3       # header, hero and closing trial links open the Start panel in Housing
    assert "client_reference_id=housing" in page and "eVqaEZ3ZGbwjc1Qdm38Vi00" not in page
    assert "<h1" in page and page.count("<h1") == 1


def test_start_panel_offers_both_editions():
    from radar import config
    js = (config.ROOT / "site" / "start.js").read_text()
    for link in ("eVqaEZ3ZGbwjc1Qdm38Vi00", "4gM8wRfIo9ob4zobdV8Vi01", "eVqeVfcwceIv5Ds4Px8Vi02", "4gM00l67O6bZ5DschZ8Vi03"):
        assert f"https://buy.stripe.com/{link}" in js
    assert 'name="crs-ed" value="energy"' in js and 'name="crs-ed" value="housing"' in js
    assert 'edition === "housing" ? "housing"' in js        # housing checkouts keep client_reference_id=housing


# --- data centres edition (beta 2026-11-26, launched 2026-12-17) ---

def _datacentres_builder():
    import importlib.util
    from radar import config
    spec = importlib.util.spec_from_file_location("build_datacentres_html", config.ROOT / "samples" / "build_datacentres_html.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_datacentres_feed_is_live():
    from radar import digest
    dc = prefilter.load_feeds()["datacentres"]
    assert dc.enabled                             # launched 2026-12-17 (ops/approvals.md)
    assert {k for k, _ in digest.DATACENTRE_SECTIONS} == set(dc.categories)


def test_datacentres_bill_patterns():
    feed = prefilter.load_feeds()["datacentres"]
    # Clearview, Dec 14 2026: the agenda misnames Bill 140 (landfills) as Bill 40
    assert prefilter.excerpt("ERO Notice 026-1114 Bill 40, The Building Ontario Faster Act, 2026", feed) == (0, "")
    assert prefilter.excerpt("Bill 140, the Building Ontario Faster Act, 2026", feed) == (0, "")
    assert prefilter.excerpt("Comments on Bill 158, Strengthening Sovereignty and Affordability Act, 2026", feed)[0] >= 1


def test_datacentres_issue_renders_its_sections():
    from radar import digest
    _, body = digest.render([{"category": "pause_icbl", "headline": "H", "municipality": "City of X", "status": "on_agenda"}],
                            "Council Radar: Data Centres", date(2026, 12, 21), feed="datacentres")
    assert "## Pauses and interim control by-laws" in body


def test_datacentres_sample_items_are_quoted_and_sourced():
    """Every item quotes text that is really in the excerpt of the agenda it links to."""
    import re
    from radar import config
    md = (config.ROOT / "samples" / "datacentres-sample.md").read_text()
    texts = {}
    for f in (config.ROOT / "data" / "excerpts").glob("*/*.json"):
        d = json.loads(f.read_text())
        texts[d["url"]] = texts.get(d["url"], "") + " " + " ".join(d["excerpt"].split())
    items = re.split(r"\n### ", md)[1:]
    councils = {i.split(":")[0] for i in items}
    assert f"**{len(items)} items from {len(councils)} municipalities in this sample.**" in md
    for item in items:
        url = re.findall(r"\((https://pub-[^)]+)\)", item)[-1]
        quotes = re.findall(r'"([^"]+)"', item)
        assert quotes, item[:60]
        for q in quotes:
            assert q in texts[url], (item[:60], q)


def test_datacentres_page_is_live_and_tagged(tmp_path):
    from radar import config
    page = (config.ROOT / "site" / "data-centres.html").read_text()
    assert page.count(config.ANALYTICS_TAG) == 1 and page.count("<h1") == 1
    for link in ("eVqaEZ3ZGbwjc1Qdm38Vi00", "4gM8wRfIo9ob4zobdV8Vi01"):
        assert page.count(link) == page.count(f"{link}?client_reference_id=datacentres") >= 2   # never an untagged link
    assert "Free%20trial%20issue%20-%20Data%20Centres" in page and 'window.CRStart={edition:"datacentres"}' in page
    assert 'Checkout shows "Council Radar: Ontario Energy"' in page     # shared Stripe product is disclosed
    assert 'href="data-centres.html"' in (config.ROOT / "site" / "index.html").read_text()
    js = (config.ROOT / "site" / "start.js").read_text()
    assert 'value="datacentres"' in js and 'edition === "datacentres" ? "datacentres"' in js
    b = _datacentres_builder()
    asof, rows = b.board((config.ROOT / "samples" / "datacentres-sample.md").read_text())
    assert asof.startswith("As of ") and len(rows) >= 5 and all(r["url"].startswith("https://") for r in rows)
    assert all(r["who"] in page for r in rows)


def test_datacentres_activity_uses_current_patterns(tmp_path):
    b = _datacentres_builder()
    day = tmp_path / "2026-12-15"; day.mkdir()
    rows = [("energy__a", "City of A", "2026-12-10", "Data Centres Study"), ("housing__a", "City of A", "2026-12-10", "data centre"),
            ("datacentres__b", "Town of B", "2026-12-10", "Bill 40, The Building Ontario Faster Act"),
            ("datacentres__c", "Town of C", "2026-09-01", "data centre")]
    for key, muni, when, text in rows:
        (day / f"{key}.json").write_text(json.dumps({"municipality": muni, "meeting_date": when, "meeting_name": "Council", "excerpt": text}))
    assert b.activity(date(2026, 12, 17), tmp_path) == {"City of A": {("2026-12-10", "Council")}}


def test_datacentres_feed_matches_real_agenda_wording():
    feeds = prefilter.load_feeds()
    feed = feeds["datacentres"]
    # wording from Hamilton (Dec 1), North Grenville (Nov 3) and Orangeville (Nov 23) agendas in data/excerpts/
    for text in ("City of Hamilton Response to Environmental Registry of Ontario Posting 026-0853",
                 "Artificial Intelligence Data Centres Study - Interim Report (City Wide)",
                 "prepare an Interim Control By-law, for a period of one (1) year, to temporarily prohibit data centre development",
                 "Township of Mulmur - Data Centres.pdf",
                 "Comments on Ontario's Data Centre Playbook and Bill 40",
                 "rezoning to permit a hyperscale campus",
                 "facilities with a peak demand of 10 MW or more (large computational loads)"):
        assert prefilter.excerpt(text, feed)[0] >= 1, text
    for text in ("Road resurfacing tender for Main Street.",
                 "Official Plan Amendment and Zoning By-law Amendment, 120 Main St",
                 "battery energy storage system support resolution",
                 "Bill 185, Cutting Red Tape, Building More Homes Act"):
        assert prefilter.excerpt(text, feed) == (0, ""), text
    # existing editions are untouched by the new block
    assert prefilter.excerpt("Township of Mulmur - Data Centres.pdf", feeds["energy"]) == (0, "")


def test_haf_guide_lists_sourced_agenda_items(tmp_path):
    from datetime import date
    from radar import guides
    paths = guides.write(date(2026, 11, 27), {"City of Markham": "city-of-markham"}, tmp_path)
    assert "guides/housing-accelerator-fund-council-agendas/" in paths
    html = (tmp_path / "housing-accelerator-fund-council-agendas" / "index.html").read_text()
    assert "fourth installment" in html and "councils/city-of-markham/" in html
    assert "Free%20trial%20issue%20-%20Housing" in html and "FAQPage" in html
    for *_, key in guides.HAF_ITEMS:
        assert guides.S[key][1].startswith("https://") and guides.S[key][1] in html.replace("&amp;", "&")


# --- homepage edition switch (web designer, 2026-11-29) ---

def test_homepage_has_two_edition_front_door():
    from radar import config
    page = (config.ROOT / "site" / "index.html").read_text()
    assert page.count(config.ANALYTICS_TAG) == 1
    assert page.count("<h1") == 1
    assert 'class="edpick"' in page
    assert 'data-edpick="energy"' in page and 'data-edpick="housing"' in page
    assert page.count('data-edpick="housing"') == 2                 # hero switch and pricing card
    # both headlines are in the HTML; CSS shows one, chosen in <head> before paint
    assert "Where does your council stand on energy projects?" in page and "What is your council deciding on new housing?" in page
    assert 'setAttribute("data-edition",e)' in page
    # energy Stripe links unchanged; housing links reused with their existing tag
    for link in ("eVqaEZ3ZGbwjc1Qdm38Vi00", "4gM8wRfIo9ob4zobdV8Vi01"):
        assert f"https://buy.stripe.com/{link}" in page
    assert "https://buy.stripe.com/eVqeVfcwceIv5Ds4Px8Vi02?client_reference_id=housing" in page
    assert "https://buy.stripe.com/4gM00l67O6bZ5DschZ8Vi03?client_reference_id=housing" in page
    assert "billing.stripe.com/p/login/eVqaEZ3ZGbwjc1Qdm38Vi00" in page
    assert "230 Regina Street North, Waterloo, ON" in page
    assert '"edition_select"' in page and 'href="housing.html"' in page
    assert "<!--HOUSINGDATA-->" in page and "<!--/HOUSINGDATA-->" in page


def test_housing_home_data_is_injected_into_homepage(tmp_path):
    import importlib.util
    from radar import config
    spec = importlib.util.spec_from_file_location("bh", config.ROOT / "samples" / "build_housing_html.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    data = {"built": "2026-11-29", "days": 30, "meetings": 4, "councils": 2, "read": 150, "rows": [
        {"n": "City of Barrie", "r": 1, "k": 1, "h": [["2026-11-25", "General Committee"]]},
        {"n": "City of Markham", "r": 1, "k": 3, "h": [["2026-12-08", "Committee of the Whole </script>"]]},
        {"n": "Town of Quiet", "r": 1}]}
    projects = mod.largest_projects((config.ROOT / "samples" / "housing-sample.md").read_text())
    home = mod.home_data(data, projects, "November 23, 2026")
    assert [r["n"] for r in home["rows"]] == ["City of Markham", "City of Barrie"]   # busiest first, quiet councils left out
    assert home["projects"] and home["projects"][0]["units"] and home["projects"][0]["url"].startswith("http")
    idx = tmp_path / "index.html"
    idx.write_text("<p>a</p><!--HOUSINGDATA--><!--/HOUSINGDATA--><p>b</p>")
    assert mod.inject_home(home, idx)
    assert mod.inject_home(home, idx)                                               # idempotent: replaces, not appends
    out = idx.read_text()
    assert out.count('id="housing-home"') == 1 and "</script>\"" not in out and "<\\/script>" in out
    blob = out.split('id="housing-home">', 1)[1].split("</script>", 1)[0]
    assert json.loads(blob)["meetings"] == 4


def test_plan_has_housing_layer():
    from radar import config
    js = (config.ROOT / "site" / "plan.js").read_text()
    assert 'opts.layer === "housing"' in js and "PLAN OF HOUSING ACTIVITY" in js and "PLAN OF ENERGY DECISIONS" in js


def test_not_ontario_slugs_are_never_loaded():
    assert "perry" not in {m["slug"] for m in cli.load_municipalities()}


def test_cancelled_meetings_are_tagged_and_dropped():
    def cal(title):
        return {"d": [{"ID": "261026ba-9b94-4596-ad2a-9a044f26cf5c", "MeetingName": "Committee Meeting",
                       "StartDate": "2026/12/15 18:30:00", "MeetingDocumentLink": [
                           {"Type": "Agenda", "Title": title, "Url": "FileStream.ashx?DocumentId=40032"}]}]}
    # North Bay, Dec 15 2026: the calendar entry's only document is a "Notice of Cancellation".
    assert escribe.parse_calendar_json(cal("Notice of Cancellation"), "northbay")[0].name == "Committee Meeting (Cancelled)"
    # Ottawa's naming for the same thing.
    ott = cal("Cancellation English - Audit 10 Nov 2026 (AODA) ")
    ott["d"][0]["MeetingDocumentLink"][0]["Type"] = "AdditionalDocuments"
    assert escribe.parse_calendar_json(ott, "ottawa")[0].name.endswith("(Cancelled)")
    # Report titles that merely mention a cancellation leave the meeting alone.
    for t in ("Agenda", "Tax Cancellation Report s. 357", "Report on cancellation of the 2027 budget meeting"):
        assert escribe.parse_calendar_json(cal(t), "x")[0].name == "Committee Meeting"
    from radar import tracker
    assert tracker._meeting_rank("Committee Meeting (Cancelled)") == 2
    assert tracker._meeting_rank("CANCELLED - Regular Council") == 2
    assert tracker._meeting_rank("Regular Council") == 0


def test_bill_140_guide_lists_sourced_agenda_items(tmp_path):
    from datetime import date
    from radar import guides
    paths = guides.write(date(2026, 12, 16), {"Township of Clearview": "township-of-clearview"}, tmp_path)
    assert "guides/bill-140-building-ontario-faster-act/" in paths
    html = (tmp_path / "bill-140-building-ontario-faster-act" / "index.html").read_text()
    assert "section 17.5" in html and "PDS-083-26" in html and "councils/township-of-clearview/" in html
    assert "Free%20trial%20issue%20-%20Housing" in html and "FAQPage" in html
    for *_, key in guides.BILL140_ITEMS:
        assert guides.S[key][1].startswith("https://") and guides.S[key][1] in html.replace("&amp;", "&")


def test_sudbury_barrie_guide_lists_sourced_agenda_items(tmp_path):
    from datetime import date
    from radar import guides
    paths = guides.write(date(2026, 12, 17), {"Township of Clearview": "township-of-clearview"}, tmp_path)
    assert "guides/sudbury-barrie-transmission-line/" in paths
    html = (tmp_path / "sudbury-barrie-transmission-line" / "index.html").read_text()
    assert "Hanmer" in html and "Essa" in html and "councils/township-of-clearview/" in html
    assert "FAQPage" in html and "2026-265" in html
    for *_, key in guides.SBTL_ITEMS:
        assert guides.S[key][1].startswith("https://") and guides.S[key][1] in html.replace("&amp;", "&")


def test_data_centre_moratorium_guide_follows_the_board(tmp_path):
    from radar import config, guides
    paths = guides.write(date(2026, 12, 18), {"City of Mississauga": "city-of-mississauga"}, tmp_path)
    assert "guides/data-centre-moratoriums-ontario/" in paths
    html = (tmp_path / "data-centre-moratoriums-ontario" / "index.html").read_text().replace("&amp;", "&")
    _, rows = guides._pause_board()
    assert all(r["who"] in html and r["url"] in html for r in rows)        # same rows as site/data-centres.html
    assert "councils/city-of-mississauga/" in html and "FAQPage" in html and "Free%20trial%20issue%20-%20Data%20Centres" in html
    texts = {}
    for f in (config.ROOT / "data" / "excerpts").glob("*/*.json"):
        d = json.loads(f.read_text())
        texts[d["url"]] = texts.get(d["url"], "") + " " + " ".join(d["excerpt"].split())
    for _, what, _, key in guides.DCM_ITEMS:                                # quotes are really in the agenda text
        url = guides.S[key][1]
        assert url in html
        for q in re.findall(r'"([^"]+)"', what):
            assert q in texts[url], q


def test_guides_state_the_live_council_count(tmp_path):
    from radar import config, guides
    n = json.loads((config.ROOT / "data" / "health.json").read_text())["municipalities_configured"]
    assert guides.councils_read() == n
    src = (config.ROOT / "radar" / "guides.py").read_text()
    assert "150 Ontario councils" not in src and "<strong>150</strong>" not in src


def test_coverage_flag_answers_every_council(capsys):
    import importlib.util
    from radar import config
    spec = importlib.util.spec_from_file_location("outreach_check_cov", config.ROOT / "tools" / "outreach_check.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    assert mod.main(["--coverage", "Milton", "--coverage", "Guelph"]) == 0
    out = capsys.readouterr().out
    assert "Milton" in out and "Guelph" in out


def test_energy_feed_catches_wording_missed_on_dec_21():
    feeds = prefilter.load_feeds()
    # Bruce County (Jan 7, 2027), Kincardine, South Huron (Dec 21, 2026) and Arran-Elderslie agendas in data/excerpts/
    for text in ("Chad Richards, Bruce Power - Bruce C Project",
                 "Bruce C update - Impact Statement submission",
                 "Provincial Guidance for Municipal Energy System Planning",
                 "Proposed Provincial Aggregate Licensing Changes and Energy Planning Guideline",
                 "Written Deputation ERO 026-1167",
                 "Invitation to Membership on the Multi-Municipal Energy Working Group"):
        assert prefilter.excerpt(text, feeds["energy"])[0] >= 1, text
    assert prefilter.excerpt("Delegation: Bruce C. Smith re: snow clearing", feeds["energy"]) == (0, "")


# --- housing follow-up (expansion research, 2026-12-24) ---

def test_housing_sample_items_are_quoted_and_sourced():
    """Every housing sample item quotes text that is really in the saved excerpt of a document it links to."""
    import re
    from radar import config
    md = (config.ROOT / "samples" / "housing-sample.md").read_text()
    texts = {}
    for f in (config.ROOT / "data" / "excerpts").glob("*/*.json"):
        d = json.loads(f.read_text())
        texts[d["url"]] = texts.get(d["url"], "") + " " + " ".join(d["excerpt"].split())
    items = re.split(r"\n### ", md)[1:]
    councils = {i.split(":")[0] for i in items}
    assert f"**{len(items)} items from {len(councils)} municipalities in this sample.**" in md
    for item in items:
        urls = re.findall(r"\((https://pub-[^)]+)\)", item)
        quotes = re.findall(r'"([^"]+)"', item)
        assert urls and quotes, item[:60]
        for q in quotes:
            assert any(q in texts.get(u, "") for u in urls), (item[:60], q)


def test_housing_prefilter_masks_boilerplate():
    from radar import prefilter
    feed = prefilter.load_feeds()["housing"]
    noise = [
        "Any person or public body that has no interest in the matter may appeal the decision of the Committee of "
        "Adjustment to the Ontario Land Tribunal.",
        "otherwise, the Ontario Land Tribunal (OLT) may dismiss the appeal.",
        "having considered whether a plan of subdivision of the land in accordance with Section 51 of the said Act is necessary",
        "By-Law to Deem Part of a Plan of Subdivision, Previously Registered, Not to Be a Registered Plan of Subdivision",
        "rename the portion of Clement Drive within Registered Plan of Subdivision 2M-1997 to Larry Kings Drive",
        "Delegation re: Ontario Psychiatric Association (OPA) Proposed Reforms to Ontario Mental Health Law. OPA Proposals Statement",
    ]
    for text in noise:
        assert prefilter.excerpt(text, feed) == (0, ""), text
    news = [
        "Council directs the City Solicitor to attend the Ontario Land Tribunal hearing in support of refusal",
        "OPA 75 and ZBA-11-2026 for 15117 Medway Road",
        "Draft Plan of Subdivision 19T-16V007, 5445 Kirby Road",
        "Rezoning to permit 126 units on Logie Street",
    ]
    for text in news:
        assert prefilter.excerpt(text, feed)[0] >= 1, text
    # the window around a real hit still carries the original text, boilerplate included
    _, ex = prefilter.excerpt("Appeals may be made to the Ontario Land Tribunal. Official Plan Amendment 12 adopted.", feed)
    assert "Ontario Land Tribunal" in ex and "Official Plan Amendment 12" in ex


def test_housing_committee_of_adjustment_counts_only_sizeable_variances():
    from radar import prefilter
    feed = prefilter.load_feeds()["housing"]
    coa = "Committee of Adjustment - Panel 2"
    routine = ("Minor Variance A-30-2026, 1380 Traditional Trail. Related Site Plan application SPC 24 159325 and "
               "Zoning By-law Amendment file. Appeals go to the Ontario Land Tribunal (OLT).")
    assert prefilter.excerpt(routine, feed, coa) == (0, "")
    assert prefilter.excerpt(routine, feed, "Planning Committee")[0] >= 1      # same words elsewhere still count
    big = "Minor variance to facilitate the construction of a 19-storey apartment building with 480 dwelling units"
    assert prefilter.excerpt(big, feed, coa)[0] >= 1
    # other feeds ignore meeting names
    assert prefilter.excerpt("battery energy storage system", prefilter.load_feeds()["energy"], coa)[0] >= 1


def test_pending_hands_over_only_the_newest_copy_of_a_document(tmp_path, monkeypatch, capsys):
    from radar import __main__ as cli
    monkeypatch.setattr(cli.config, "DATA_DIR", tmp_path)
    for day, key, text in [("2026-12-15", "x:agenda:1", "first"), ("2026-12-16", "x:agenda:2", "other"),
                           ("2026-12-17", "x:agenda:1", "revised")]:
        d = tmp_path / "excerpts" / day
        d.mkdir(parents=True, exist_ok=True)
        (d / f"housing__{key.replace(':', '_')}.json").write_text(json.dumps({"doc_key": key, "excerpt": text}))
    assert cli.main(["pending", "--feed", "housing", "--since", "2026-12-14"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["count"] == 2 and out["older_copies_skipped"] == 1
    assert [e["excerpt"] for e in out["excerpts"]] == ["other", "revised"]


def test_not_ontario_slugs_stay_off_the_housing_page_and_gaps_list(tmp_path):
    """2026-12-28: Perry, Georgia's old excerpts still showed as 'Township of Perry' with 4 housing meetings on the site."""
    import importlib.util
    import json
    from datetime import date
    from radar import config
    assert "perry" in config.NOT_ONTARIO
    root = config.ROOT
    spec = importlib.util.spec_from_file_location("bh", root / "samples" / "build_housing_html.py")
    bh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bh)
    day = tmp_path / "2026-12-14"
    day.mkdir()
    for slug, muni in (("perry", "Township of Perry"), ("collingwood", "Town of Collingwood")):
        (day / f"housing__{slug}_agenda_x.json").write_text(json.dumps(
            {"doc_key": f"{slug}:agenda:x", "municipality": muni, "meeting_date": "2026-12-14", "meeting_name": "Council"}))
    act = bh.housing_activity(date(2026, 12, 28), excerpts=tmp_path)
    assert "Town of Collingwood" in act and "Township of Perry" not in act
    spec = importlib.util.spec_from_file_location("og", root / "tools" / "outreach_gaps.py")
    og = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(og)
    ex = tmp_path / "data" / "excerpts" / "2026-12-14"
    ex.mkdir(parents=True)
    for f in day.iterdir():
        (ex / f.name).write_text(f.read_text())
    got = og.activity(tmp_path, date(2026, 12, 1))
    assert "collingwood" in got and "perry" not in got


# --- aggregates beta feed (collect-only, 2026-12-31) ---

def test_aggregates_feed_is_collect_only():
    feeds = prefilter.load_feeds()
    ag = feeds["aggregates"]
    assert ag.collect and not ag.enabled          # excerpts saved daily, never built or sent
    assert {"licence_application", "policy_pause", "provincial_response", "other_relevant"} <= set(ag.categories)
    # a beta feed must not change what the live editions match
    assert prefilter.excerpt("Proposed Provincial Aggregate Licensing Changes", feeds["energy"]) == (0, "")


def test_aggregates_feed_matches_real_agenda_wording():
    feed = prefilter.load_feeds()["aggregates"]
    # wording copied from agendas saved in data/excerpts (Dec 2026)
    for text in ("8.1.3 ARA Application, Dumond Aggregate Pit 1. Email Notice on ARA Application.pdf",
                 "rezone the southern portion of the subject property from M1 (General Industrial Zone) to M3 "
                 "(Mineral Aggregate Resource Zone), for limited aggregate processing",
                 "THAT Council award the RFP Aggregate Resource Policy Review to Nethery Planning",
                 "Niagara Escarpment Plan Amendment PS-229-25 Walker Duntroon Quarry",
                 "Proposed Aggregate Licensing changes Comments December 2026 ERO 026-1112.pdf",
                 "to redesignate a portion of the subject lands from Extractive Industrial to Agricultural",
                 "Feedback on Proposed Changes to Aggregate Resources Act and O. Reg 244/97",
                 "Top Aggregate Producing Municipalities of Ontario (TAPMO) - Executive Committee Election",
                 "application for a Class A licence for a below-water extraction sand and gravel pit",
                 "MNR - Notification Letter to Municipalities - Permit Transformation under the ARA.pdf",
                 "Proposed Provincial Aggregate Licensing Changes and Energy Planning Guideline"):
        assert prefilter.excerpt(text, feed)[0] >= 1, text
    for text in ("Tender for Granular A and Granular B supply, 2027 road program",
                 "Road resurfacing on Quarry Road from Main Street to Side Road 5",
                 "Site plan for 1250 Quarry Lane, a 12-unit townhouse block",
                 "Quarry Park washroom replacement",
                 "the aggregate of all grants shall not exceed $50,000",
                 "battery energy storage system support resolution"):
        assert prefilter.excerpt(text, feed) == (0, ""), text
