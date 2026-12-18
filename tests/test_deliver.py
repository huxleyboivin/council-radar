"""Buttondown delivery, with a fake HTTP session (no network)."""
from radar import config, deliver


class Resp:
    def __init__(self, data, code=200):
        self._d, self.status_code, self.text = data, code, str(data)

    def json(self):
        return self._d


class FakeButtondown:
    def __init__(self, tags, subs=None, merge_on_patch=False):
        self.tags, self.subs, self.merge = tags, subs or {}, merge_on_patch
        self.posts, self.headers = [], []

    def get(self, url, params=None, timeout=None, headers=None):
        self.headers.append(headers)
        if url.endswith("/tags"):
            return Resp({"results": [{"name": n, "id": i} for n, i in self.tags.items()], "next": None})
        tag = (params or {}).get("tag")
        return Resp({"results": [{"id": k, "tags": list(v)} for k, v in self.subs.items() if tag in v], "next": None})

    def post(self, url, json=None, timeout=None, headers=None):
        self.posts.append(json); self.headers.append(headers)
        return Resp({"id": f"em_{len(self.posts)}", "status": json.get("status")})

    def patch(self, url, json=None, timeout=None, headers=None):
        sid = url.rsplit("/", 1)[1]
        self.subs[sid] = sorted(set(self.subs[sid]) | set(json["tags"])) if self.merge else json["tags"]
        return Resp({"id": sid, "tags": self.subs[sid]})


ISSUE = "# Council Radar: Ontario Energy Projects\n*Week of November 23, 2026*\n\n**1 items from 1 municipalities this week.**\n"


def test_issue_subject_and_audiences(tmp_path):
    p = tmp_path / "2026-11-23-energy.md"; p.write_text(ISSUE)
    subject, body = deliver.issue_from_markdown(p)
    assert subject == "Council Radar: Ontario Energy Projects | week of November 23, 2026"
    plan = deliver.plan_weekly(subject, body)
    assert [x["tag"] for x in plan] == ["active", "trial-1", "trial-2"]
    for x in plan:  # CASL footer on every audience
        assert "230 Regina Street North, Waterloo, ON" in x["body"] and "Reply 'unsubscribe'" in x["body"]
    assert "trial issue 1 of 2" in plan[1]["body"] and "trial issue 2 of 2" in plan[2]["body"]
    assert "trial issue" not in plan[0]["body"]


def test_send_weekly_filters_by_tag_id_and_skips_missing_tags(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({"active": "tag_a", "trial-1": "tag_t1"}, {"s": ["active"], "r": ["trial-1"]})
    res = deliver.send_weekly("S", ISSUE, mode="draft", session=fake)
    assert [r.get("skipped") for r in res] == [None, None, "tag does not exist yet"]
    assert [p["filters"]["filters"][0]["value"] for p in fake.posts] == ["tag_a", "tag_t1"]
    assert all(p["status"] == "draft" for p in fake.posts)
    assert all("X-Buttondown-Live-Dangerously" not in h for h in fake.headers)  # drafts need no confirmation
    assert all(h["Authorization"] == "Token k" and h["X-API-Version"] == deliver.API_VERSION for h in fake.headers)


def test_real_send_sets_live_header(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({"active": "tag_a"}, {"s": ["active"]})
    deliver.send_weekly("S", ISSUE, mode="send", session=fake)
    assert fake.posts[0]["status"] == "about_to_send"
    assert fake.headers[-1]["X-Buttondown-Live-Dangerously"] == "true"


def test_advance_trials_moves_each_reader_one_step(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({}, {"s1": ["trial-1"], "s2": ["trial-2", "law"], "s3": ["active"]})
    deliver.advance_trials(session=fake)
    assert fake.subs == {"s1": ["trial-2"], "s2": ["law", "trial-ended"], "s3": ["active"]}


def test_advance_trials_stops_if_patch_merges(monkeypatch):
    import pytest
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({}, {"s1": ["trial-1"]}, merge_on_patch=True)
    with pytest.raises(RuntimeError, match="merged"):
        deliver.advance_trials(session=fake)


def test_no_key_means_no_call(monkeypatch):
    import pytest
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "")
    with pytest.raises(RuntimeError, match="not set"):
        deliver.send_weekly("S", ISSUE, session=FakeButtondown({}))


# ---- per edition (2026-12-18) ----
HOUSING = ISSUE.replace("Ontario Energy Projects", "Ontario Land Development & Housing")


def test_each_edition_has_its_own_audiences_and_stripe_links():
    import yaml
    enabled = {k for k, f in yaml.safe_load((config.ROOT / "feeds.yaml").read_text()).items() if f.get("enabled")}
    assert enabled <= set(deliver.EDITIONS)  # a newly launched edition can't be forgotten here
    tags = [t for feed in deliver.EDITIONS for t in deliver.audience_tags(feed)]
    assert len(tags) == len(set(tags)) and deliver.audience_tags("energy") == ["active", "trial-1", "trial-2"]
    plan = deliver.plan_weekly("S", HOUSING, feed="housing")
    assert [x["tag"] for x in plan] == ["housing-active", "housing-trial-1", "housing-trial-2"]
    weekly_task = (config.ROOT / "ops" / "weekly_task.md").read_text()
    for feed, ed in deliver.EDITIONS.items():
        line = deliver.trial_line(1, feed)
        assert ed["founding"] in line and ed["team"] in line
        assert ed["founding"] in weekly_task and ed["team"] in weekly_task


def test_paid_issues_never_go_in_the_public_archive(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({"active": "t"}, {"s": ["active"]})
    for mode in ("draft", "send"):
        deliver.send_weekly("S", ISSUE, mode=mode, session=fake)
    assert len(fake.posts) == 2 and all(p["archival_mode"] == "disabled" for p in fake.posts)


def test_audience_with_no_readers_gets_no_email(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({"active": "a", "trial-1": "b", "trial-2": "c"}, {"s": ["trial-1"]})
    res = deliver.send_weekly("S", ISSUE, mode="send", session=fake)
    assert [r.get("skipped") for r in res] == ["no readers", None, "no readers"] and len(fake.posts) == 1


def test_rerun_after_a_crash_skips_audiences_already_sent(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({"active": "a", "trial-1": "b"}, {"s": ["active"], "r": ["trial-1"]})
    res = deliver.send_weekly("S", ISSUE, mode="send", session=fake, already=[{"tag": "active", "id": "em_0", "status": "sent"}])
    assert [p["filters"]["filters"][0]["value"] for p in fake.posts] == ["b"]
    assert res[0]["id"] == "em_0"


def test_advance_trials_touches_only_its_edition(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({}, {"s": ["trial-1", "housing-trial-1"], "t": ["housing-trial-2"]})
    deliver.advance_trials(session=fake, feed="housing")
    assert fake.subs == {"s": ["trial-1", "housing-trial-2"], "t": ["housing-trial-ended"]}


def test_readers_with_tag_does_not_trust_an_ignored_filter(monkeypatch):
    """If Buttondown ignored ?tag=, everyone would come back; only count those who really have the tag."""
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")

    class Ignores(FakeButtondown):
        def get(self, url, params=None, timeout=None, headers=None):
            return super().get(url, None, timeout, headers) if url.endswith("/tags") else \
                Resp({"results": [{"id": k, "tags": [{"name": t} for t in v]} for k, v in self.subs.items()], "next": None})
    fake = Ignores({}, {"a": ["active"], "b": ["housing-active"]})
    assert [s["id"] for s in deliver.readers_with_tag("housing-active", session=fake)] == ["b"]


def test_setup_tags_creates_only_missing_and_reports_plan_limit(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")

    class Tags(FakeButtondown):
        free = False

        def post(self, url, json=None, timeout=None, headers=None):
            if self.free:
                return Resp({"code": "feature_disabled"}, 403)
            self.tags[json["name"]] = "new_" + json["name"]
            return Resp({"id": "x"}, 201)
    fake = Tags({"active": "a"})
    made = deliver.setup_tags(session=fake)
    assert "active" not in made["created"] and len(fake.tags) == 4 * len(deliver.EDITIONS)
    blocked = Tags({}); blocked.free = True
    assert deliver.setup_tags(session=blocked)["blocked"] == "feature_disabled"


def test_test_send_goes_only_to_the_business_inbox(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    fake = FakeButtondown({})
    urls = []
    real = fake.post
    fake.post = lambda url, **k: (urls.append(url), real(url, json=dict({"status": "draft"}, **k.pop("json")), **k))[1]
    deliver.send_test("S", ISSUE, feed="housing", session=fake)
    assert fake.posts[0]["status"] == "draft" and fake.posts[0]["subject"].startswith("[TEST] ")
    assert urls[1].endswith("/emails/em_1/send-draft") and fake.posts[1]["recipients"] == ["councilradaron@gmail.com"]
    assert "housing" in fake.posts[0]["body"] and "230 Regina Street North" in fake.posts[0]["body"]


def test_stripe_and_billing_links_are_clickable():
    body = deliver.plan_weekly("S", HOUSING, feed="housing")[1]["body"]
    for url in (deliver.EDITIONS["housing"]["founding"], deliver.EDITIONS["housing"]["team"], deliver.BILLING_PORTAL):
        assert f"[{url}]({url})" in body


def _send_issue(tmp_path, monkeypatch, fake, day, *extra):
    from radar import __main__ as cli
    out = tmp_path / "issues"; out.mkdir(exist_ok=True)
    (out / "last_issue.txt").write_text(day); (out / f"{day}-energy.md").write_text(ISSUE)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path); monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")
    for verb in ("get", "post", "patch"):
        monkeypatch.setattr(deliver.requests, verb, getattr(fake, verb))
    assert cli.main(["send-issue", "--mode", "send", "--max-age", "2", *extra]) == 0
    return out / f"{day}-energy.buttondown.json"


def test_late_run_still_sends_once_and_stale_issue_never_does(tmp_path, monkeypatch):
    from datetime import date, timedelta
    fake = FakeButtondown({"active": "a"}, {"s": ["active"]})
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    receipt = _send_issue(tmp_path, monkeypatch, fake, yesterday)
    assert receipt.exists() and len(fake.posts) == 1
    _send_issue(tmp_path, monkeypatch, fake, yesterday)
    assert len(fake.posts) == 1
    _send_issue(tmp_path, monkeypatch, fake, (date.today() - timedelta(days=3)).isoformat())
    assert len(fake.posts) == 1
    _send_issue(tmp_path, monkeypatch, fake, yesterday, "--feed", "housing")  # not rendered: quietly skipped
    assert len(fake.posts) == 1


def test_no_readers_leaves_no_receipt(tmp_path, monkeypatch):
    from datetime import date
    assert not _send_issue(tmp_path, monkeypatch, FakeButtondown({}), date.today().isoformat()).exists()


def test_newsletter_setup_returns_only_safe_fields(monkeypatch):
    monkeypatch.setattr(config, "BUTTONDOWN_API_KEY", "k")

    class News:
        def get(self, url, **k):
            return Resp({"results": [{"id": "n1", "api_key": "SECRET"}]})

        def patch(self, url, json=None, **k):
            assert url.endswith("/newsletters/n1")
            return Resp({**json, "api_key": "SECRET"})
    assert deliver.setup_newsletter(session=News()) == deliver.NEWSLETTER


def test_every_data_saving_workflow_caps_git_and_fails_if_the_push_never_lands():
    import yaml
    saving = []
    for p in (config.ROOT / ".github" / "workflows").glob("*.yml"):
        for job in yaml.safe_load(p.read_text())["jobs"].values():
            for step in job["steps"]:
                run = step.get("run", "")
                if "git push" in run:
                    saving.append(p.name)
                    assert "timeout 120 git push && exit 0" in run and run.rstrip().endswith("exit 1"), p.name
                    assert job.get("timeout-minutes"), p.name
    assert {"daily.yml", "weekly.yml"} <= set(saving)
