from datetime import date

from tools.outreach_stats import stats, upper_limit


def row(email, day, stage="initial", status="sent", template="H", segment="housing"):
    return {"email": email, "date": day, "stage": stage, "status": status, "template": template, "segment": segment}


def test_counts_people_not_emails_and_waits_a_week():
    rows = [row("a@x.ca", "2026-12-01"), row("a@x.ca", "2026-12-08", "followup", "replied", "R"),  # reply credits H
            row("b@x.ca", "2026-12-01", status="bounced"), row("c@x.ca", "2026-12-17"),
            row("d@x.ca", "2026-12-02", template="K"), row("m@x.ca", "2026-12-01", segment="media")]
    got = {g["key"]: g for g in stats(rows, today=date(2026, 12, 18))}
    assert set(got) == {"H", "K", "ALL"}
    assert (got["H"]["sent"], got["H"]["bounced"], got["H"]["waited"], got["H"]["replied"]) == (3, 1, 1, 1)
    assert (got["K"]["waited"], got["K"]["replied"], got["ALL"]["sent"]) == (1, 0, 4)


def test_upper_limit():
    assert abs(upper_limit(0, 35) - 0.082) < 0.001  # 1 - 0.05 ** (1/35)
    assert upper_limit(0, 0) == 1.0
