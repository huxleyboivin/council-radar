import importlib.util
import sys
from datetime import date
from pathlib import Path

spec = importlib.util.spec_from_file_location("followups_due", Path(__file__).resolve().parent.parent / "tools" / "followups_due.py")
fd = importlib.util.module_from_spec(spec)
sys.modules["followups_due"] = fd
spec.loader.exec_module(fd)

NAMES = {"barrie": "City of Barrie", "hamilton": "City of Hamilton"}


def row(email, d, stage="initial", status="sent", org="Acme", template="K", segment="enterprise",
        src="https://pub-barrie.escribemeetings.com/Meeting.aspx?Id=1"):
    return {"date": d, "email": email, "name": "", "organization": org, "segment": segment, "template": template,
            "stage": stage, "thread_id": "t" + email[:3], "personalization_source_url": src, "status": status}


def test_holiday_pacing_and_one_followup_ever():
    rows = [row("a@x.ca", "2026-12-14"), row("b@y.ca", "2026-12-15", org="Y"),
            row("b@y.ca", "2026-12-22", stage="followup", org="Y"),         # already followed up
            row("c@z.ca", "2026-12-16", status="replied", org="Z"),        # replied: chief of staff answers
            row("d@w.ca", "2026-12-17", status="bounced", org="W")]        # bounced
    q = fd.due(rows, [], today=date(2026, 12, 28), not_before=date(2027, 1, 4), names=NAMES)
    assert [x["email"] for x in q] == ["a@x.ca"]
    assert q[0]["status"] == "from 2027-01-04"                              # nothing during the pause
    q = fd.due(rows, [], today=date(2027, 1, 4), not_before=date(2027, 1, 4), names=NAMES)
    assert q[0]["status"] == "due" and q[0]["council"] == "City of Barrie"
    assert q[0]["fresh_items"] == 'python tools/council_report.py "City of Barrie" --since 2026-12-14'


def test_seven_days_after_the_first_email():
    q = fd.due([row("a@x.ca", "2026-12-30")], [], today=date(2027, 1, 4), not_before=date(2027, 1, 4), names=NAMES)
    assert q[0]["status"] == "from 2027-01-06"


def test_one_person_per_firm_per_run_and_suppression():
    rows = [row("t@gowling.com", "2026-12-10", org="Gowling WLG (Michael Polowin)"),
            row("m@gowling.com", "2026-12-17", org="Gowling WLG"),
            row("x@blocked.ca", "2026-12-14", org="B")]
    supp = [{"email_or_domain": "blocked.ca"}]
    q = fd.due(rows, supp, today=date(2027, 1, 5), not_before=date(2027, 1, 4), names=NAMES)
    assert [x["status"] for x in q] == ["due", "next run (same firm)"]


def test_link_pitches_are_not_sales_followups_and_templates_map():
    rows = [row("l@blog.ca", "2026-12-10", template="link_A", segment="links", org="Blog"),
            row("a@dev.ca", "2026-12-10", template="A", segment="energy", org="Dev", src="")]
    q = fd.due(rows, [], today=date(2027, 1, 4), not_before=date(2027, 1, 4), names=NAMES)
    assert len(q) == 1 and q[0]["template"] == "Follow-up (A and B)" and q[0]["council"] == ""
    assert fd.followup_template("H") == fd.followup_template("K") == "Follow-up K (K, E, H, J)"


def test_rows_before_the_reset_were_held_on_purpose():
    rows = [row("old@x.ca", "2026-11-16", template="A", src=""), row("new@y.ca", "2026-12-14", org="Y")]
    q = fd.due(rows, [], today=date(2027, 1, 4), not_before=date(2027, 1, 4), names=NAMES)
    assert [x["email"] for x in q] == ["new@y.ca"]


def test_auto_reply_hold_date_in_notes():
    r = row("u@sw.ca", "2026-12-22", org="Soloway Wright")
    r["notes"] = "Preview ... | 2026-12-23 chief of staff: auto-reply, away until Jan 4; follow-up no earlier than 2027-01-05."
    q = fd.due([r], [], today=date(2027, 1, 4), not_before=date(2027, 1, 4), names=NAMES)
    assert q[0]["status"] == "from 2027-01-05"
    q = fd.due([r], [], today=date(2027, 1, 5), not_before=date(2027, 1, 4), names=NAMES)
    assert q[0]["status"] == "due"


def test_new_documents_counts_only_meetings_after_the_first_email(tmp_path):
    import json
    day = tmp_path / "2026-12-20"
    day.mkdir()
    for i, (muni, when) in enumerate([("City of Barrie", "2026-12-14"), ("City of Barrie", "2026-12-16"),
                                      ("City of Barrie", "2026-12-16"), ("City of Hamilton", "2026-12-20")]):
        key = "barrie:agenda:same" if i == 2 else f"k{i}"
        (day / f"housing__{i}.json").write_text(json.dumps({"municipality": muni, "meeting_date": when, "feed": "housing",
                                                              "doc_key": "barrie:agenda:same" if i == 1 else key}))
    q = [{"council": "City of Barrie", "first_email": "2026-12-14"}, {"council": "", "first_email": "2026-12-14"}]
    assert fd.new_documents(q, excerpts_dir=tmp_path) == {("City of Barrie", "2026-12-14"): 1}


def test_next_meetings_picks_the_next_council_or_planning_meeting(tmp_path):
    import sqlite3
    db = tmp_path / "radar.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE meetings (meeting_id TEXT, municipality TEXT, slug TEXT, name TEXT, start TEXT, url TEXT, seen_at TEXT)")
    con.executemany("INSERT INTO meetings (meeting_id, municipality, name, start) VALUES (?, ?, ?, ?)", [
        ("1", "City of Hamilton", "Corporate Services Committee", "2027-01-11T09:30:00"),
        ("2", "City of Hamilton", "Planning Committee", "2027-01-12T09:30:00"),
        ("3", "City of Hamilton", "Planning Committee", "2026-12-01T09:30:00"),
        ("4", "City of Markham", "CANCELLED Council", "2027-01-05T09:30:00"),
        ("5", "City of Markham", "Heritage Markham Committee", "2027-01-06T09:30:00"),
        ("6", "City of Markham", "Council", "2027-01-20T09:30:00"),
        ("7", "Town of Elsewhere", "Council", "2027-01-05T09:30:00"),
    ])
    con.commit()
    con.close()
    q = [{"council": "City of Hamilton"}, {"council": "City of Markham"}, {"council": ""}]
    assert fd.next_meetings(q, db=db, today="2027-01-04") == {
        "City of Hamilton": ("2027-01-12", "Planning Committee"),
        "City of Markham": ("2027-01-20", "Council"),
    }


def test_retired_mailboxes_are_listed_until_a_followup_is_logged_under_their_name():
    first = dict(row("kim@old.ca", "2026-12-22", status="address_retired"), name="Kim M")
    other = row("x@acme.ca", "2026-12-22")
    assert [r["email"] for r in fd.retired([first, other])] == ["kim@old.ca"]
    # her follow-up goes to the new published address, logged under the same name
    fu = dict(row("kim@new.ca", "2027-01-05", stage="followup"), name="Kim M")
    assert fd.retired([first, other, fu]) == []
    # retired people never show up as due (the old address is suppressed)
    assert fd.due([first], [{"email_or_domain": "kim@old.ca"}], date(2027, 1, 5), date(2027, 1, 4), names=NAMES) == []
