import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import council_report as cr  # noqa: E402

NAMES = ["Township of Chatsworth", "City of Pickering", "Township of Perry", "City of Perth"]


def test_find_council():
    assert cr.find_council("Chatsworth", NAMES) == "Township of Chatsworth"
    assert cr.find_council("city of pickering", NAMES) == "City of Pickering"
    assert cr.find_council("Per", NAMES) is None  # ambiguous
    assert cr.find_council("Greater Napanee", NAMES) is None


def _excerpt(tmp, day, **kw):
    d = {"feed": "energy", "doc_key": "chatsworth:agenda:1", "municipality": "Township of Chatsworth",
         "meeting_name": "Council Meeting", "meeting_date": "2026-12-16", "doc_title": "Council Meeting Agenda",
         "url": "https://pub-chatsworth.escribemeetings.com/Meeting.aspx?Id=1", "excerpt": "x"}
    d.update(kw)
    p = tmp / day
    p.mkdir(exist_ok=True)
    (p / f"{d['feed']}__{d['doc_key'].replace(':', '_')}.json").write_text(json.dumps(d))


def test_items_dedupe_filter_and_render(tmp_path):
    _excerpt(tmp_path, "2026-12-11", excerpt="old copy")
    _excerpt(tmp_path, "2026-12-12", excerpt="1. CALL TO ORDER " + "routine " * 80 +
             "7.1 Samuel Buckstein, Superior Energy Inc. - Saugeen Solar Project")
    _excerpt(tmp_path, "2026-12-12", doc_key="chatsworth:agenda:0", meeting_date="2026-11-04")  # before the term
    _excerpt(tmp_path, "2026-12-12", doc_key="pickering:agenda:9", municipality="City of Pickering")
    _excerpt(tmp_path, "2026-12-12", doc_key="chatsworth:agenda:2", feed="housing")
    items = cr.load_items("Township of Chatsworth", {"energy"}, "2026-11-15", tmp_path)
    assert len(items) == 1 and "Saugeen Solar" in items[0]["excerpt"]
    out = cr.render("Township of Chatsworth", items, [], "2026-11-15", 10,
                    patterns={"energy": [re.compile(r"solar", re.I)]})
    assert "Saugeen Solar Project" in out.split("Excerpt:")[1].split("\n")[0]  # centred on the hit
    assert "Status (from the document): TODO" in out and "None published yet" in out
    assert len(cr.load_items("Township of Chatsworth", {"energy", "housing"}, "2026-11-15", tmp_path)) == 2


def test_next_meetings_skip_cancelled(tmp_path):
    db = tmp_path / "r.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE meetings (meeting_id TEXT, municipality TEXT, slug TEXT, name TEXT, start TEXT, url TEXT, seen_at TEXT)")
    con.executemany("INSERT INTO meetings VALUES (?,?,?,?,?,?,?)", [
        ("a", "City of North Bay", "northbay", "Committee Meeting (Cancelled)", "2026-12-15T18:30:00", "u1", ""),
        ("b", "City of North Bay", "northbay", "Council Meeting", "2026-12-15T18:30:00", "u2", ""),
        ("c", "City of North Bay", "northbay", "Accessibility Advisory Committee", "2026-12-16T10:00:00", "u3", ""),
        ("d", "City of North Bay", "northbay", "Council Meeting", "2026-12-01T18:30:00", "u4", "")])
    con.commit()
    con.close()
    assert cr.next_meetings("City of North Bay", date(2026, 12, 14), db_path=db) == [
        ("Council Meeting", "2026-12-15T18:30:00", "u2")]
