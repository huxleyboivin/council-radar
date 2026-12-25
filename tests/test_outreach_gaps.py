import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

spec = importlib.util.spec_from_file_location("outreach_gaps", Path(__file__).resolve().parent.parent / "tools" / "outreach_gaps.py")
og = importlib.util.module_from_spec(spec)
sys.modules["outreach_gaps"] = og
spec.loader.exec_module(og)


def make_repo(tmp: Path) -> Path:
    (tmp / "municipalities.yaml").write_text(
        "- {name: City of Guelph, platform: escribe, slug: guelph}\n"
        "- {name: City of Kingston, platform: escribe, slug: cityofkingston}\n"
        "- {name: City of Barrie, platform: escribe, slug: barrie}\n"
        "- {name: Town of Tweed, platform: escribe, slug: tweed}\n")
    ex = tmp / "data" / "excerpts"
    for day, name, meeting in [
        ("2026-12-10", "housing__guelph_postminutes_a.json", ("2026-12-01", "Council Planning")),
        ("2026-12-04", "housing__guelph_merged_a.json", ("2026-12-01", "Council Planning")),   # same meeting twice
        ("2026-12-16", "housing__guelph_postminutes_b.json", ("2026-12-10", "Committee of Adjustment")),
        ("2026-12-04", "housing__cityofkingston_merged_c.json", ("2026-12-03", "Planning Committee")),
        ("2026-12-02", "housing__barrie_agenda_d.json", ("2026-12-02", "General Committee")),
        ("2026-12-02", "energy__tweed_agenda_e.json", ("2026-12-08", "Council Meeting")),
        ("2026-09-01", "housing__tweed_agenda_old.json", ("2026-09-01", "Council")),           # outside the window
    ]:
        (ex / day).mkdir(parents=True, exist_ok=True)
        (ex / day / name).write_text(json.dumps({"meeting_date": meeting[0], "meeting_name": meeting[1]}))
    out = tmp / "outreach"
    (out / "ready").mkdir(parents=True)
    (out / "log.csv").write_text(
        "date,email,name,organization,segment,template,stage,thread_id,subject,address_source_url,personalization_source_url,status,notes\n"
        "2026-12-21,a@b.ca,A,Barriston Law,enterprise,K,initial,t1,s,,https://pub-barrie.escribemeetings.com/Meeting.aspx?Id=1,sent,\n"
        "2026-12-14,c@d.ca,C,Build Consulting,housing,H,initial,t2,s,,,sent,preview https://getcouncilradar.ca/brief.html?for=Build&c=guelph\n"
        "2026-12-14,e@f.ca,E,Some Paper,media,A,initial,t3,s,,https://pub-cityofkingston.escribemeetings.com/x,sent,\n"
        "2026-12-15,g@h.ca,G,Tweed Solar,energy,A,initial,t4,s,,,sent,preview https://getcouncilradar.ca/brief.html?for=TS&c=tweed\n")
    (out / "named_contacts.csv").write_text(
        "date,name,title,org,municipality,covered,reason,source_url,note,status\n")
    (out / "ready" / "2027-01-06.md").write_text("## 1. Alex Ciccone, Garrod Pickfield (a@g.ca) · segment enterprise · City of Guelph\n")
    return tmp


def test_untouched_first_then_busiest(tmp_path):
    rows = og.gaps(make_repo(tmp_path), today=date(2026, 12, 25), days=45)
    assert [r["council"] for r in rows] == ["City of Kingston", "City of Guelph", "City of Barrie", "Town of Tweed"]
    kingston = rows[0]
    assert kingston["touches"] == []            # the media email doesn't count as a sales touch
    guelph = next(r for r in rows if r["slug"] == "guelph")
    assert guelph["meetings"] == 2              # one meeting saved twice counts once
    assert any("Build Consulting" in t for t in guelph["touches"])   # c=guelph in the preview link
    assert "ready 2027-01-06" in guelph["touches"]
    barrie = next(r for r in rows if r["slug"] == "barrie")
    assert any("Barriston" in t for t in barrie["touches"])          # pub-barrie in the source URL


def test_short_preview_slug_maps_to_the_council(tmp_path):
    rows = og.gaps(make_repo(tmp_path), today=date(2026, 12, 25), days=45)
    tweed = next(r for r in rows if r["slug"] == "tweed")
    assert any("Tweed Solar" in t for t in tweed["touches"])


def test_feed_filter(tmp_path):
    rows = og.gaps(make_repo(tmp_path), today=date(2026, 12, 25), days=45, feed="energy")
    assert [r["council"] for r in rows] == ["Town of Tweed"]
    assert rows[0]["by_feed"] == {"energy": 1}
