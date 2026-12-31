import importlib.util
import sys
from datetime import date
from pathlib import Path

spec = importlib.util.spec_from_file_location("email_lint", Path(__file__).resolve().parent.parent / "tools" / "email_lint.py")
el = importlib.util.module_from_spec(spec)
sys.modules["email_lint"] = el
spec.loader.exec_module(el)

FOOT = ('Huxley Boivin\nCouncil Radar · 230 Regina Street North, Waterloo, ON\n'
        'If you\'d rather not hear from me again, just reply "no thanks" and I won\'t follow up.\n')


def email(n, who, addr, body, sources="Sources: https://pub-x.escribemeetings.com/Meeting.aspx?Id=1\n"):
    return f"## {n}. {who} ({addr}) · segment housing · City of X\n\n**Subject:** X: agendas\n\nHi,\n\n{body}\n\n{FOOT}\n{sources}\n---\n\n"


def make_repo(tmp: Path) -> Path:
    out = tmp / "outreach"
    (out / "ready").mkdir(parents=True)
    (out / "followups").mkdir()
    (out / "suppression.csv").write_text("email_or_domain,reason,date\nbad@gone.ca,bounced,2026-12-01\nblocked.com,asked,2026-12-01\n")
    (out / "log.csv").write_text(
        "date,email,name,organization,segment,template,stage,thread_id,subject,address_source_url,personalization_source_url,status,notes\n"
        "2026-12-21,sent@firm.ca,S,Firm,housing,K,initial,t1,s,,,sent,\n"
        "2026-12-21,bad@gone.ca,B,Gone,housing,K,initial,t2,s,,,address_retired,\n")
    return tmp


def run(tmp, name, text, today="2027-01-04", folder="ready"):
    f = tmp / "outreach" / folder / name
    f.write_text(text)
    return {h.split(". ", 1)[1].split(" (")[0]: (s, why) for s, _, h, why in el.lint([f], date.fromisoformat(today), root=tmp)}


def test_clean_fresh_email_is_ok_and_sources_line_may_hold_links(tmp_path):
    tmp = make_repo(tmp_path)
    r = run(tmp, "2027-01-07.md", "# Ready (chief of staff, 2026-12-29)\n\n" + email(1, "Ann", "ann@firm.ca", "- Dec 7: approved, 9 to 0."))
    assert r["Ann"] == ("OK", "")


def test_links_domains_addresses_footer_and_em_dash_are_errors(tmp_path):
    tmp = make_repo(tmp_path)
    text = "# Ready (chief of staff, 2026-12-29)\n\n" + "".join([
        email(1, "Url", "u@a.ca", "See https://getcouncilradar.ca/housing.html"),
        email(2, "Dom", "d@a.ca", "See getcouncilradar.ca for more."),
        email(3, "Mail", "m@a.ca", "Write to me at councilradaron@gmail.com"),
        email(4, "Dash", "x@a.ca", "One item \u2014 approved."),
        "## 5. NoFoot (n@a.ca) · housing · City of X\n\n**Subject:** s\n\nHi,\n\nHuxley\n\n---\n",
        email(6, "Fine", "f@a.ca", "J. Mark said 1.5 storeys at St. Thomas."),
    ])
    r = run(tmp, "2027-01-07.md", text)
    assert r["Url"][0] == "ERROR" and "URL" in r["Url"][1]
    assert r["Dom"][0] == "ERROR" and "getcouncilradar.ca" in r["Dom"][1]
    assert r["Mail"][0] == "ERROR" and "email address" in r["Mail"][1]
    assert r["Dash"][0] == "ERROR" and "em dash" in r["Dash"][1]
    assert r["NoFoot"][0] == "ERROR" and "CASL" in r["NoFoot"][1] and "no thanks" in r["NoFoot"][1]
    assert r["Fine"] == ("OK", "")


def test_suppressed_address_or_domain_is_an_error(tmp_path):
    tmp = make_repo(tmp_path)
    text = "# F\n\n" + email(1, "Dom", "a@blocked.com", "item") + email(2, "Ok", "a@fine.ca", "item")
    r = run(tmp, "2027-01-04.md", text, folder="followups")
    assert r["Dom"][0] == "ERROR" and "suppression" in r["Dom"][1]
    assert r["Ok"][0] == "OK"


def test_ready_email_already_sent_is_sent_even_if_since_suppressed(tmp_path):
    tmp = make_repo(tmp_path)
    text = "# Ready (chief of staff, 2026-12-21)\n\n" + email(1, "Sent", "sent@firm.ca", "item") + email(2, "Gone", "bad@gone.ca", "item")
    r = run(tmp, "2026-12-21.md", text)
    assert r["Sent"][0] == "SENT" and r["Gone"][0] == "SENT"


def test_old_ready_file_is_stale_only_when_its_council_posted_newer_documents(tmp_path):
    tmp = make_repo(tmp_path)
    (tmp / "municipalities.yaml").write_text("- {name: City of X, platform: escribe, slug: cityx}\n"
                                             "- {name: Town of Y, platform: escribe, slug: towny}\n")
    text = "# Template K emails, ready for January (chief of staff, 2026-12-24)\n\n" + email(1, "Old", "o@firm.ca", "item")
    # under 7 days: OK whatever has posted
    assert run(tmp, "2027-01-05.md", text, today="2026-12-31")["Old"] == ("OK", "")
    # over 7 days, nothing newer from City of X (only an older document and another council's newer one)
    for day, name in [("2026-12-20", "housing__cityx_agenda_a.json"), ("2027-01-02", "housing__towny_agenda_b.json")]:
        (tmp / "data" / "excerpts" / day).mkdir(parents=True, exist_ok=True)
        (tmp / "data" / "excerpts" / day / name).write_text("{}")
    ok = run(tmp, "2027-01-05.md", text, today="2027-01-05")["Old"]
    assert ok[0] == "OK" and "nothing newer" in ok[1]
    # a newer City of X document, saved twice (agenda re-saved), counts once
    for day in ("2027-01-02", "2027-01-03"):
        (tmp / "data" / "excerpts" / day).mkdir(parents=True, exist_ok=True)
        (tmp / "data" / "excerpts" / day / "housing__cityx_agenda_c.json").write_text("{}")
    stale = run(tmp, "2027-01-05.md", text, today="2027-01-05")["Old"]
    assert stale[0] == "STALE" and "1 newer document" in stale[1] and "12 days" in stale[1]
    # follow-up files are re-drafted by tools/agenda_watch.py, so age never applies to them
    assert run(tmp, "2027-01-04.md", text.replace("Template K", "Follow-ups"), today="2027-01-05", folder="followups")["Old"][0] == "OK"


def test_repo_files_have_no_errors_today():
    files = sorted((el.ROOT / "outreach" / "ready").glob("*.md")) + sorted((el.ROOT / "outreach" / "followups").glob("*.md"))
    errors = [r for r in el.lint(files, date(2027, 1, 4)) if r[0] == "ERROR"]
    assert errors == []


def test_same_firm_lists_unsent_colleagues_only(tmp_path):
    tmp = make_repo(tmp_path)
    ready = tmp / "outreach" / "ready" / "2027-01-07.md"
    ready.write_text("# Ready (chief of staff, 2026-12-29)\n\n"
                     + email(1, "Ann", "ann@law.ca", "- item")
                     + email(2, "Sam", "sam@firm.ca", "- item"))
    fu = tmp / "outreach" / "followups" / "x-2027-01-05.md"
    fu.write_text("# Follow-ups\n\n" + email(1, "Bo", "bo@law.ca", "- item") + email(2, "Cy", "cy@firm.ca", "- item")
                  + email(3, "Di", "di@gmail.com", "- item") + email(4, "Ed", "ed@gmail.com", "- item"))
    # Sam is not in log.csv as an initial, so firm.ca has two pending emails (Sam, Cy); gmail.com is ignored
    firms = el.same_firm([ready, fu], root=tmp)
    assert set(firms) == {"law.ca", "firm.ca"}
    assert len(firms["law.ca"]) == 2 and "gmail.com" not in firms


def test_same_firm_skips_already_sent_ready_email(tmp_path):
    tmp = make_repo(tmp_path)
    ready = tmp / "outreach" / "ready" / "2026-12-21.md"
    ready.write_text("# Ready (chief of staff, 2026-12-20)\n\n" + email(1, "S", "sent@firm.ca", "- item"))
    fu = tmp / "outreach" / "followups" / "2027-01-04.md"
    fu.write_text("# Follow-ups\n\n" + email(1, "S", "sent@firm.ca", "- item"))
    assert el.same_firm([ready, fu], root=tmp) == {}


def test_address_pending_is_hold_not_error_and_text_is_still_checked(tmp_path):
    tmp = make_repo(tmp_path)
    good = email(1, "Wait", "x@y.ca", "- Dec 16: on the agenda.").replace("(x@y.ca)", "(address pending: browser desk 2026-12-31)")
    bad = email(2, "Link", "x@y.ca", "See https://getcouncilradar.ca").replace("(x@y.ca)", "(address pending)")
    plain = email(3, "None", "x@y.ca", "item").replace("(x@y.ca)", "")
    r = run(tmp, "2027-01-08.md", "# Ready (chief of staff, 2026-12-31)\n\n" + good + bad + plain)
    assert r["Wait"][0] == "HOLD"
    assert r["Link"][0] == "ERROR" and "URL" in r["Link"][1]
    none = next(v for k, v in r.items() if k.startswith("None"))
    assert none[0] == "ERROR" and "no (address)" in none[1]
