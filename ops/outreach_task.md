# Daily outreach task (weekdays, 1:37 pm Toronto)

Owner: Huxley Boivin. Sends from councilradaron@gmail.com, signed as Huxley Boivin.
Files: `outreach/prospects.csv` (research list), `outreach/log.csv` (every email sent),
`outreach/suppression.csv` (never contact), `outreach/emails.md` (templates A, B, C and the follow-up).

## Hard limits
- At most **20 new prospects** and **20 follow-ups** per run. These are ceilings, not targets: never pad the list. One initial email and at most one
  follow-up per person, ever. Never more than one person per organization per run.
- Only email an address that the person or company **publishes themselves** (company contact page,
  team or bio page, press release, the author line on their own publication). Never guess or
  construct an address from a pattern, and never use data brokers or lead databases.
  Record the page in `address_source_url`.
- Skip any page that says it doesn't accept unsolicited commercial email. Skip personal (non-business)
  addresses, government and municipal staff, councillors, and residents' groups.
- Skip inboxes meant for something other than business inquiries: media, press, communications,
  investor relations, community engagement or project-feedback addresses (for example media@,
  press@, communication@, ir@, communityengagement@). Press releases are fine as a source of facts,
  but not as a source of addresses unless the address is listed for business or sales inquiries.
  Also skip individual contacts that only appear in regulatory or securities filings (OEB, SEC, SEDAR).
- Check for bounces again at the end of the run, after sending, and add any to `suppression.csv`.
- Never contact anyone in `suppression.csv` (matching email or domain) or anyone already in
  `log.csv` with stage `initial`, except for that one follow-up.
- Every claim in an email must be true and checkable: the project or publication you mention needs
  a source URL (`personalization_source_url`). Don't invent familiarity, mutual contacts or results.
- Every email ends with: `Council Radar · 230 Regina Street North, Waterloo, ON` and
  `If you'd rather not hear from me again, just reply "no thanks" and I won't follow up.`
- **Stop sending immediately** and notify the owner if: 2 or more bounces in this run or the last
  one, any Gmail warning, rate-limit or suspension notice, or any complaint.

## Holiday pacing, Dec 21, 2026 to Jan 3, 2027 (chief of staff, 2026-12-18)
Each person gets one follow-up ever, so don't spend it on an empty office.
- Dec 21 and 22: new initial emails are fine. **No follow-ups.**
- Dec 23 to Jan 3: send nothing. Still check replies and bounces, then use the run to verify addresses (method below).
- From Monday Jan 4: follow-ups for the Dec 10 to 22 initials, oldest first (`python tools/followups_due.py`: 37 people, so two runs at
  20 a day), each with a new item from that person's council (Follow-up K). Michael Polowin
  (Gowling) also waits until Jan 4 or later, because Thomas Timmins at the same firm was emailed on Dec 17.

## Steps
1. `git pull`. Read `log.csv` and `suppression.csv`.
2. **Replies first.** Search Gmail (`-in:sent newer_than:14d`) for replies from anyone in `log.csv`,
   and for bounces (`from:mailer-daemon OR subject:"Delivery Status Notification"`).
   - "no thanks", unsubscribe, stop, not interested, any negative reply: add to `suppression.csv`
     and set their log status to `opted_out`. Don't reply.
   - Bounce: status `bounced`, add to suppression.
   - Out-of-office: note it, and push the follow-up past their return date.
   - "Yes" to a Follow-up W: status `replied`, and add a row to `outreach/agenda_watch.csv` (email, name, council, meeting_id,
     meeting_date, meeting_name, thread_id, requested). The chief of staff sends the list when `python tools/agenda_watch.py due` shows it.
   - Interested, asking a question, or wanting a trial: status `replied`. **Don't answer**; tell the
     owner (they reply personally). A trial request also goes through the weekly task's trial path.
3. **Follow-ups.** Run `python tools/followups_due.py`: it lists everyone owed their one follow-up (7+ days, no reply, not
   bounced or suppressed, one person per firm per run, holiday pacing), oldest first, with the council their first email was about.
   Send each as a reply in the same thread (`replyThreadId` = `thread_id`). First emails on K, E, H or J get **Follow-up K**
   in `outreach/emails.md`: one new item from that council since the first email (the command is printed under each row).
   A and B get the A/B follow-up with one real item from the latest issue in `data/issues/`. Log stage `followup`.
   **Since 2026-12-25, start from `python tools/agenda_watch.py draft`** (run it after the morning collect, on the day you send): it
   writes `outreach/followups/<today>.md` with every due follow-up already drafted. **Follow-up W** (council has nothing newer, but a
   dated meeting 3+ days away whose agenda isn't posted) is finished and goes as written, template `followup-W` in log.csv.
   **Follow-up K** rows name the newest saved document: open it and replace the TODO with the item in the document's own words.
   A/B rows: as above.
   **Since 2026-12-28 the file is finished end to end.** A K item written ahead of time goes in `outreach/followups/items.csv`
   (thread_id, item, source_url, written) so the morning re-run keeps it ("Follow-up K, finished"); an item starting `ISSUE`
   records that the newer documents were read and hold nothing worth sending. Everyone with no newer item and no next meeting
   (and every A/B first email) gets **Follow-up I**: one real item from the newest issue of their edition, their own council
   first, never an item whose council document names their firm or their surname. Newer documents now exclude the meeting the
   first email was about and anything naming the prospect's own firm (on Dec 28, 5 of 7 K drafts pointed at the prospect's own
   application). Log I as template `followup-I`. Send W, K-finished and I as written; read each once before sending.
4. **Find new prospects** until there are 20 good ones (fewer is fine; never pad the list):
   - Proponents and consultants named in this week's findings and pending excerpts
     (`data/issues/*-findings.json`, `python -m radar pending --feed energy --since <last week>`),
     e.g. a developer seeking a municipal support confirmation or presenting to council.
   - New IESO procurement results and qualified-applicant lists, and Ontario energy trade news
     (energy-storage.news, pv-magazine, Renewables Now, North American Windpower, Daily Commercial News)
     from the last month.
   - The unused rows of `outreach/prospects.csv`.
   Standing approvals: read `ops/approvals.md`. Law and consulting groups and large developers may get template E (enterprise pilot) instead of B.
   Priority: developers with an active Ontario project needing municipal support (template A) >
   law and consulting energy groups (B) > associations (C, at most 1 a month).
   **Housing edition (since 2026-11-24):** also prospect homebuilders, land developers, planning consultancies and
   land-use law groups named as applicants, agents or counsel in `python -m radar pending --feed housing` and
   `data/issues/*-housing-findings.json` (template H), using only addresses they publish for business contact. Same hard
   limits; housing and energy sends share the 20-per-run ceiling. Buyer types and examples: `ops/expansion/2026-11-23-housing-buyers.md`.
   **Data centres edition (since 2026-12-17):** prospect data centre developers and operators, industrial landlords marketing
   data-centre-ready sites, power developers offering bring-your-own generation, and law or planning firms that have published on
   the Playbook or on municipal pauses (named authors first). Template J, or E for the $990 pilot. Same hard limits and the shared
   20-per-run ceiling. Never contact residents, delegations or advocacy groups named on agendas. Buyer types and firms:
   `ops/expansion/2026-11-26-data-centres.md`; current facts and sources: `samples/datacentres-sample.md`. Segment `datacentres`.
   **Start from `outreach/agenda_leads.csv` (since 2026-11-27).** `python tools/agenda_leads.py --write` ranks the firms
   named next to "submitted by / Agent: / Applicant: / on behalf of" in our housing excerpts (corporate names only,
   already-contacted orgs dropped). Each row has the agenda URL to use as `personalization_source_url`. It never
   contains addresses: a row with `status=needs_address` still needs one the firm publishes itself. When the address is
   found (here, or by the browser desk), set the row's `status` to `address_found <email> <source url>` and add the firm
   to `prospects.csv`; when none is published, set `no_published_address`. Prefer `consultant` rows (one consultancy
   files at many councils); find the parent company before emailing a `site_company` row.
   Add new organizations to `prospects.csv` with an evidence URL.
5. **Check, then send.** Before each email run
   `python tools/outreach_check.py --email <address> --org "<organization>" --source <address_source_url> [--stage followup] [--municipality "<council>"]`.
   It enforces the hard limits above (role inboxes, personal/government domains, filing sources, suppression,
   one initial and one follow-up). If it prints `DO NOT SEND`, don't send. If it warns that the prospect's council
   is not read, use the sample link, not a preview link, and don't imply we track that council.
   Send one email per prospect from `emails.md`, filling every bracket with real, sourced details.
   **No URLs or bare domains in initial emails or follow-ups** (since 2026-11-23; the Gmail connector wraps every
   link in a google.com/url redirect, see `ops/gmail_link_wrapping.md`). Templates offer the preview or sample
   on request ("reply 'preview'"). Still check the prospect's preview resolves before sending Template A:
   `https://getcouncilradar.ca/brief.html?for=<Company>&c=<municipality>[,<municipality>]` (`c` takes the short
   municipality name or the full slug), and record it in the `notes` column of log.csv so the chief of staff can send it
   when they reply. Templates B and C point to the sample, https://getcouncilradar.ca/sample.html, on request.
   Plain text, no attachments, no tracking. Log each send in `log.csv`, including the Gmail `thread_id`.
6. Commit `outreach/` and push (rebase first).
7. **Notify the owner** (push notification and one email to councilradaron@gmail.com) only if something was sent or needs them: new emails sent
   (organization, person, why), follow-ups sent, replies needing them, opt-outs, bounces, and anything
   that made you stop.

## Which first email to use (weekly review, 2026-12-18)
From Dec 21, use **template K (report first)** for every new housing and law-firm prospect whose council we read, instead of H
or E. Keep A, B and J for energy and data centre prospects, and H or E only when there is no council we read to report on.
- **Why:** every first email so far described the product and asked for a reply to see it. 56 people have received one and one has
  replied (Blakes, thanks only). The free-report offer has only ever gone out as a second email, to 6 people.
- **What the numbers can and can't say:** only 29 of the 56 have had a week to answer, and 1 reply in 29 is still consistent with a true
  reply rate of up to about 15%. So this is a judgement, not a proven fix. Don't split a run between two templates: the numbers are
  too small to compare. Send about 40 K emails, then compare with `python tools/outreach_stats.py`, which counts people, not
  emails, and only those who have had 7+ days.
- Log them with `template` = `K` and the same segment as before.

## Ready-to-send emails (chief of staff, since 2026-12-21)
When a `prospects.csv` row's notes say `ready: outreach/ready/<date>.md`, the whole email is already written there with its items
checked against the council's document. Run `outreach_check.py` as usual, then send that text unchanged (without the "Sources" line).
Log it with the template and segment given there. If the file is more than 7 days old, refresh the council items first.
**Before any send (since 2026-12-29): `python tools/email_lint.py`.** It checks every email in `outreach/ready/*.md` and
`outreach/followups/*.md`: no URL, bare domain or email address in the text, the CASL footer and "no thanks" line, no em dash,
nobody in `suppression.csv`. For ready emails it prints SENT (already in log.csv), OK, or **STALE**: the file is over 7 days old
*and* its council has posted documents since it was written, so refresh the items from those. An old ready email whose council
has posted nothing since (most of the holiday-written ones) says "send as written". Never send an email the lint marks ERROR;
fix the text and re-run. Run it again after `python tools/agenda_watch.py draft` rewrites the day's follow-up file.
**HOLD** (since 2026-12-31) means the heading says "(address pending ...)": the email is written but its address still waits
on a check, usually a browser-desk row. Don't send it until the confirmed address is in the heading and the lint says OK.

## Pipeline depth
`python tools/outreach_check.py --pipeline` lists every prospect that passes the pre-send checks today
(named contacts first). Run it at the start; if it shows fewer than 5, spend the run verifying addresses
for `outreach/agenda_leads.csv` rows marked `needs_address` (method below) before sending.

## Verifying addresses from a cloud run (found 2026-12-15)
Unattended runs can't fetch a URL that you type or remember: WebFetch asks for permission, nobody answers, and the
fetch fails ("permission prompt timed out", the reason many Nov and Dec runs skipped prospects). A URL that a
WebSearch result returned in the same run fetches without a prompt. So:
1. `WebSearch` with `allowed_domains` set to the firm's own domain, e.g. query "contact" or "<person> bio",
   `allowed_domains: ["ajclarke.com"]`. Domain-restricted searches return the firm's own contact, team and bio pages.
2. `WebFetch` the exact URL from those results and ask for every email address printed, with its label.
3. Record the page in `address_source_url` as usual. Pages that show only a form or phone numbers:
   mark the lead `no_published_address` and move on.
Open web searches without a domain mostly return directories and data brokers, which we never use as sources.
