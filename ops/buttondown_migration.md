# Buttondown migration (prepared 2026-11-24 by the chief of staff)

Why: the Gmail connector rewrites every link to google.com/url (`ops/gmail_link_wrapping.md`). Buttondown sends
plain links, adds its own unsubscribe, and keeps subscriber data out of this public repo.

## Status, 2026-12-18 (weekly review): built and tested for every edition, waiting on one $9/month add-on
- The key works (account username `huxleys`). Creating a tag answers `feature_disabled`: the free plan has no tags, and
  Buttondown's pricing page lists "Tagging & segmentation" at $9/month. Buying it is Huxley's decision, and **there is no reason to
  buy it until the first trial reader or subscriber exists**. Until then Gmail delivers.
- Tested: energy and housing issues sent as drafts to councilradaron@gmail.com. Source links arrive plain, not
  wrapped in google.com/url.
- Fixed because of that test: Stripe and billing links weren't clickable in the HTML version; the sender showed as
  "Huxley's Boivin" (now Council Radar, replies go to councilradaron@gmail.com).
- Issues are sent with `archival_mode: disabled` and the newsletter archive is off. Without that, paid issues could have
  been public on buttondown.com.
- Run by hand from Actions, workflow **buttondown-account**: `status`, `setup` (creates the tags, safe to repeat), `test`.

**To finish, once the add-on is on (about 10 minutes):** run `setup`; add readers with their tags; run `status` and check the reader
counts; run weekly-issue by hand in draft mode; then set `RADAR_DELIVERY_MODE=send` (repo variable, Huxley: cloud runs can't
reach that setting) and change step 5 of `ops/weekly_task.md` in the same sitting.

## What's ready in the repo
- `radar/deliver.py`: pinned API version `2026-11-10`; `send_weekly()` sends one email per audience tag
  (`active`, `trial-1`, `trial-2`), filtered by tag ID, each with the CASL footer and, for trials, the
  "trial issue N of 2" line with both Stripe links (same text as `ops/weekly_task.md`). Sends set
  `X-Buttondown-Live-Dangerously` (required for `about_to_send` on API 2026-04-01+; the old `send()` would
  have failed with `sending_requires_confirmation`). `advance_trials()` moves readers trial-2 -> trial-ended,
  then trial-1 -> trial-2, and stops if Buttondown merges tags instead of replacing them.
- `python -m radar send-issue [--issue data/issues/<date>-energy.md] [--mode draft|send] [--dry-run]`.
  Writes `data/issues/<date>-energy.buttondown.json` (email IDs and counts only) and refuses to send the same
  issue twice.
- `.github/workflows/weekly.yml`: Mondays 9:11 a.m. Toronto, after the weekly task pushes the issue. Does
  nothing without the secret; skips if this week's issue isn't rendered; defaults to **draft** mode.
- Tests: `tests/test_deliver.py` (fake HTTP session, no network).
- Fixed: `radar digest --deliver` no longer marks findings sent when it only created a draft.

## Switch-over checklist (weekly business review owns this once the secret exists)
1. DONE 2026-12-11: Buttondown account created; API key saved as the Actions secret `BUTTONDOWN_API_KEY_HUXLEY` (weekly.yml reads either name).
2. In Buttondown, create tags `active`, `trial-1`, `trial-2`, `trial-ended` (tags need the Basic plan or
   higher per Buttondown's docs; if the free plan lacks tags, that's a spending decision for Huxley).
3. Import current active and trial readers from the subscriber sheet with their tag (Buttondown import, or
   the browser desk). Use type `regular` only for people who asked or paid, so nobody gets a surprise opt-in email.
4. Run the workflow by hand in draft mode; check the three drafts in Buttondown: footer, trial line, links plain.
5. Send a test to councilradaron@gmail.com; "Show original" should show plain getcouncilradar.ca links.
6. Update `ops/weekly_task.md` step 5: the weekly task renders and pushes, but no longer emails subscribers from
   Gmail (it only adds new trial readers to Buttondown). Then set the repo variable `RADAR_DELIVERY_MODE=send`.
   Do these two together, or readers get the issue twice.

## Still open
- New trial readers: the Claude tasks don't hold the API key. Options: Buttondown's public embed-subscribe
  form from the site's Start panel (tag `trial-1`; needs the Buttondown username), or the browser desk adds them.
- `GET /v1/subscribers?tag=`: the code passes the tag name and re-checks every reader returned. If Buttondown wants the ID,
  `status` will show 0 readers for a tag that has some: fix `readers_with_tag()` before switching to `send`.

## Housing edition (added 2026-11-24; DONE 2026-12-18, data centres too: `EDITIONS` in radar/deliver.py)
`send_weekly()` covers the energy edition only. Before switching to `send`, extend it per edition: tags
`housing-active`, `housing-trial-1`, `housing-trial-2` (or a `feed` custom field), the housing Stripe links from
`samples/build_housing_html.py` in the trial line, and `python -m radar send-issue --feed housing` in weekly.yml.
If dedicated Stripe products for housing are created (`ops/stripe.md`), use those links.
