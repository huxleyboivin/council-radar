import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("agenda_watch", Path(__file__).resolve().parent.parent / "tools" / "agenda_watch.py")
aw = importlib.util.module_from_spec(spec)
sys.modules["agenda_watch"] = aw
spec.loader.exec_module(aw)


def make_db(path, meetings, documents=()):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE meetings (meeting_id TEXT PRIMARY KEY, municipality TEXT, slug TEXT, name TEXT, start TEXT, url TEXT, seen_at TEXT)")
    con.execute("CREATE TABLE documents (doc_key TEXT PRIMARY KEY, meeting_id TEXT, title TEXT, url TEXT, text_hash TEXT, fetched_at TEXT, status TEXT, error TEXT)")
    for mid, muni, name, start in meetings:
        con.execute("INSERT INTO meetings VALUES (?,?,?,?,?,?,?)", (mid, muni, "", name, start, f"https://x/{mid}", ""))
    for key, mid, status in documents:
        con.execute("INSERT INTO documents VALUES (?,?,?,?,?,?,?,?)", (key, mid, "Agenda", "", "", "", status, ""))
    con.commit()
    con.close()


def q(council, first="2026-12-15", name="Nick Pileggi", template="Follow-up K (K, E, H, J)", status="due"):
    return {"council": council, "first_email": first, "name": name, "organization": "MSH", "email": "n@msh.ca",
            "segment": "housing", "thread_id": "t1", "template": template, "status": status}


def test_next_meeting_skips_close_special_posted_and_advisory_meetings(tmp_path):
    db = tmp_path / "r.db"
    make_db(db, [
        ("m1", "City of Markham", "Council", "2027-01-05T09:30:00"),                 # within 3 days of Jan 4
        ("m2", "City of Markham", "Special Council Meeting", "2027-01-08T09:30:00"),  # special
        ("m3", "City of Markham", "Heritage Advisory Committee", "2027-01-09T09:30:00"),
        ("m4", "City of Markham", "Development Services Committee", "2027-01-11T09:30:00"),  # agenda already posted
        ("m5", "City of Markham", "Council", "2027-01-13T09:30:00"),
    ], documents=[("d4", "m4", "ok")])
    got = aw.next_meeting_rows({"City of Markham"}, "2027-01-04", db=db)
    assert got["City of Markham"]["meeting_id"] == "m5"


def test_draft_picks_w_k_or_ab_and_emails_have_no_urls(tmp_path):
    ex = tmp_path / "excerpts" / "2026-12-20"
    ex.mkdir(parents=True)
    (ex / "a.json").write_text(json.dumps({"municipality": "City of Guelph", "meeting_date": "2026-12-18",
                                           "meeting_name": "Council", "doc_title": "Council Agenda", "url": "https://src/1"}))
    queue = [q("City of Guelph"), q("City of Hamilton", name=""), q("Town of Nowhere", name="J. Mark Joblin"),
             q("City of Barrie", template="Follow-up (A and B)"), q("City of Barrie", status="from 2027-01-05")]
    docs = aw.newest_documents(queue, excerpts_dir=tmp_path / "excerpts")
    meetings = {"City of Hamilton": {"meeting_id": "h1", "start": "2027-01-12T09:30:00", "name": "Planning Committee", "url": "https://x/h1"}}
    text = aw.render(queue, meetings, docs, "2027-01-04")
    assert ("4 due: 0 Follow-up K finished, 1 Follow-up K (item to write from the source), 1 Follow-up W (next-meeting offer), "
            "0 Follow-up I (latest-issue item), 2 to write by hand") in text
    assert "Hamilton's next Planning Committee is on Tuesday, January 12" in text and 'Just reply "yes"' in text
    assert "One more from Guelph since my last note: December 18, Council: [TODO" in text
    assert "Hello,\n\nHamilton's" in text            # role inbox: no first name
    for block in text.split("**Subject:**")[1:]:
        body = block.split("\n---")[0]
        assert "http" not in body and "230 Regina Street North" in body and "no thanks" in body


def test_first_name_and_short_council():
    assert aw.first_name("J. Mark Joblin") == "Mark"
    assert aw.first_name("Andrew L. Jeanrie") == "Andrew"
    assert aw.first_name("") == ""
    assert aw.short_council("County of Dufferin") == "Dufferin County"
    assert aw.short_council("Township of King") == "King"


def test_watch_due_lists_only_unsent_meetings_with_saved_documents(tmp_path):
    db = tmp_path / "r.db"
    make_db(db, [("m1", "City of Hamilton", "Planning Committee", "2027-01-12"),
                 ("m2", "City of Guelph", "Council", "2027-01-12"),
                 ("m3", "City of Barrie", "Council", "2027-01-12")],
            documents=[("d1", "m1", "ok"), ("d3", "m3", "ok"), ("d2", "m2", "error")])
    watch = [{"email": "a@x.ca", "meeting_id": "m1", "sent": ""}, {"email": "b@y.ca", "meeting_id": "m2", "sent": ""},
             {"email": "c@z.ca", "meeting_id": "m3", "sent": "2027-01-08"}]
    assert [w["email"] for w in aw.watch_due(watch, db=db)] == ["a@x.ca"]


def _excerpt(dirpath, name, **d):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / name).write_text(json.dumps(d))


def test_newer_document_skips_the_first_emails_meeting_and_the_prospects_own_file(tmp_path):
    ex = tmp_path / "excerpts" / "2026-12-20"
    _excerpt(ex, "a.json", municipality="Municipality of Middlesex Centre", meeting_date="2026-12-16", meeting_name="Council",
             doc_title="Council Agenda", doc_key="middlesexcentre:agenda:e2761141-4573-4e16-b3f4-5703e7f4fe13",
             url="https://x/?Id=e2761141-4573-4e16-b3f4-5703e7f4fe13", excerpt="OPA 76 filed by Zelinka Priamo Ltd (c/o Devon)")
    _excerpt(ex, "b.json", municipality="Municipality of Middlesex Centre", meeting_date="2026-12-17", meeting_name="CoA",
             doc_title="CoA Agenda", doc_key="middlesexcentre:agenda:11111111-1111-1111-1111-111111111111",
             url="https://x/?Id=11111111-1111-1111-1111-111111111111", excerpt="Minor variance filed by Zelinka Priamo Ltd.")
    _excerpt(ex, "c.json", municipality="Municipality of Middlesex Centre", meeting_date="2026-12-16", meeting_name="CoA",
             doc_title="CoA Agenda", doc_key="middlesexcentre:agenda:22222222-2222-2222-2222-222222222222",
             url="https://x/?Id=22222222-2222-2222-2222-222222222222", excerpt="Consent B-23-2026 filed by Blair Hayes")
    zp = {**q("Municipality of Middlesex Centre", first="2026-12-14", name=""), "organization": "Zelinka Priamo Ltd.",
          "first_meetings": ["e2761141-4573-4e16-b3f4-5703e7f4fe13"]}
    docs = aw.newest_documents([zp], excerpts_dir=tmp_path / "excerpts")
    assert docs[(zp["council"], zp["first_email"])]["url"].endswith("22222222-2222-2222-2222-222222222222")


def test_org_key():
    assert aw.org_key("Zelinka Priamo Ltd.") == "zelinka priamo"
    assert aw.org_key("Strik, Baldinelli, Moniz Ltd. (SBM)") == "strik baldinelli"
    assert aw.org_key("CountryWide Homes") == "countrywide"
    assert aw.names_prospect("Draft Plans of Subdivision for Countrywide Homes (D12-443)", "CountryWide Homes")


def test_items_csv_finishes_k_or_sends_to_issue_item_and_issue_item_avoids_the_prospects_own_matter(tmp_path):
    items_csv = tmp_path / "items.csv"
    items_csv.write_text("thread_id,item,source_url,written\n"
                         "t1,\"December 16, Committee of Adjustment: consent B-23-2026 at 15845 Ilderton Road.\",https://s/1,2026-12-28\n"
                         "t2,ISSUE: nothing worth sending,https://s/2,2026-12-28\n")
    items = aw.load_items(items_csv)
    issue = {"housing": [
        {"municipality": "City of Pickering", "meeting_date": "2026-12-14", "status": "decided", "headline": "Pickering OLT direction",
         "evidence": "the confidential direction", "source_url": "https://p/1", "issue": "2026-12-28",
         "_source_text": "Consultant Delegation: Mark Joblin, Partner, Loopstra Nixon LLP"},
        {"municipality": "City of Ottawa", "meeting_date": "2027-01-12", "status": "on_agenda", "headline": "37 Howden variance",
         "evidence": "To allow a 12-unit apartment building instead of 3 units.", "source_url": "https://o/1", "issue": "2026-12-28",
         "_source_text": ""}]}
    a = {**q("Municipality of Middlesex Centre", name=""), "thread_id": "t1"}
    b = {**q("Township of Southgate", name=""), "thread_id": "t2"}
    c = {**q("City of Pickering", name="J. Mark Joblin"), "organization": "Loopstra Nixon LLP", "thread_id": "t3"}
    docs = {(b["council"], b["first_email"]): {"meeting_date": "2026-12-16", "meeting_name": "Council", "doc_title": "x", "url": "https://s/2"}}
    text = aw.render([a, b, c], {}, docs, "2027-01-04", items=items, issue_items=issue)
    assert "1 Follow-up K finished, 0 Follow-up K (item to write from the source), 0 Follow-up W (next-meeting offer), 2 Follow-up I" in text
    assert "One more from Middlesex Centre since my last note: December 16, Committee of Adjustment: consent B-23-2026" in text
    assert "Pickering OLT direction" not in text.split("## 3.")[1]      # Joblin is named on that item's agenda
    assert "37 Howden variance" in text.split("## 3.")[1]
    assert "Nothing new from Southgate since my last note" in text
    for block in text.split("**Subject:**")[1:]:
        body = block.split("\n---")[0]
        assert "http" not in body and "230 Regina Street North" in body and "no thanks" in body and "TODO" not in body
