# Council Radar growth plan (logistics agent)

Written 2026-11-21. Owner: Huxley Boivin. Kept up to date by the "chief of staff" scheduled task, which commits it to `ops/plan.md` in the repo.

## Goals
- **Short term: first paying subscriber by Dec 18, 2026.**
- **Long term: $100,000 a month in recurring revenue.**

## Where things stand (Nov 21)
- Product: 150 of 442 Ontario councils read every day, no errors. One issue sent so far, with 3 items. Site is on getcouncilradar.ca with 159+ indexable pages, 8 guides, GA4 and Search Console coming.
- Sales: 22 cold emails in week 1, 1 polite reply (Blakes, offered 2 free issues on Nov 20), 0 trials, 0 subscribers, $0.
- Prices: $59/month founding (regular $99), $249/month team.

## The bottleneck
It's a distribution problem, not a product problem:
1. **Outreach goes to the wrong inboxes.** 15 of 22 emails went to info@ or role addresses. People buy a $249/month brief, inboxes don't. The developers with named project leads (Boralex, Kruger, Atura, Hydrostor) are on CiviCweb councils we can't read.
2. **No founder-led selling yet.** Every first B2B sale in a niche like this comes from a person talking to a person: a LinkedIn note, a 15-minute call, a free month with personal service.
3. **Thin sample.** One issue with 3 items is hard to sell. Weekly issues and coverage growth fix this over time.

## The math for $100k/month
At today's prices, $100k needs about 400 team plans or 1,700 founding seats. The Ontario energy niche alone (developers, energy law firms, consultants, Indigenous development corporations, utilities, investors) is maybe 200–400 organizations. Realistically that feed tops out around $20–40k/month. Getting to $100k takes four levers stacked together, in this order:
1. **Win the Ontario energy niche** before LT2 Window 2 proposals (expected mid-2027). Target: $5–10k/month.
2. **Add a higher tier.** For example $750–1,500/month for all councils, custom watchlists, alerts within 24 hours, historical exports and a named analyst. Law firms and large developers pay for this. (Price changes are Huxley's call.)
3. **More feeds on the same pipeline.** `feeds.yaml` already supports this. Likely candidates: land development and housing (homebuilders and planning lawyers, a much bigger market), data centres and large loads, aggregates and mining, transmission.
4. **More provinces.** Alberta, BC and Nova Scotia run renewable procurements with municipal steps.

Honest timeline: $100k/month is a 2028-scale goal. The plan is built so every month has a measurable step toward it.

## Milestones
| By | Milestone | Leading indicators |
|---|---|---|
| Dec 18, 2026 | First paying subscriber. **Missed:** 0 paying, 0 trials, 0 calls | 10 trial readers, 3 calls booked |
| Jan 9, 2027 | 2 paid (review date set Dec 10) | 10 new-council reports, 5 calls |
| Mar 31, 2027 | $1,000/month | 250+ councils read, 30 trial readers, 4 issues a month with 5+ items |
| Jul 31, 2027 | $10,000/month | Enterprise tier live, second feed in beta, ranking top 5 for "ieso lt2" |
| 2028 | $100,000/month | 3–5 feeds, 2+ provinces, enterprise and data deals |

## Next 4 weeks: getting the first sale
1. **Named-person selling (Huxley, about 20 min a day).** *Started Nov 21: first 5 in `outreach/named_contacts.csv`; daily numbers in `ops/scoreboard.md`.* Every weekday the chief of staff prepares up to 5 named decision-makers. Each comes with a sourced reason, such as their project and their council's next meeting, plus a ready-to-paste LinkedIn note. Huxley sends them from his LinkedIn. Offer: free month, and "tell me which councils you need".
2. **Concierge coverage for early customers.** For the first 5 customers, cover any council they name, including CiviCweb ones, by Huxley reading those agendas himself or signing councilradaron@gmail.com up to the council's own agenda email notices. Bots still never crawl CiviCweb.
3. **CiviCweb permission.** *Nov 21: link updated to getcouncilradar.ca; Diligent has no partnership/API form, so `ops/civicweb_permission_request.md` now routes it through the iCompass support contact on diligent.com/support, with the "Request a demo" form as fallback. Queued for the browser desk in `ops/browser_queue.md`.* *Nov 23: no web form exists; the browser desk now sends the email to customers@icompasstech.com from Gmail's web UI (queued).*
4. **Timely hooks.** Use live events (the Neoen Saugeen Shores BESS rezoning on Nov 23, new support resolutions) as the reason to reach out that week. *Nov 24: LLT RFP proposals are due Nov 26 (new guide at /guides/long-lead-time-rfp/); Tweed council takes a mayor's BESS notice of motion on Nov 26.*
5. **Distribution.** Weekly drafts of Bluesky, LinkedIn and Reddit posts built from public decisions and guides. Weekly link-building pitches to the prospects in `docs/seo/link_prospects.csv`, drafted in Gmail for Huxley to send.
6. **Warm replies get answered the same day.** The chief of staff drafts a reply in Gmail and pings Huxley.
7. **Fix wrapped links (found Nov 23).** The Gmail connector rewrites every link in every email we send to google.com/url (`ops/gmail_link_wrapping.md`). Huxley picks a sending option; until then, links work but show a Google redirect notice after about a day. *Nov 23: decided (link-free cold email, Buttondown for the issue). Nov 24: Buttondown delivery is built and tested (`ops/buttondown_migration.md`); it waits only for the `BUTTONDOWN_API_KEY` secret.*

## The agent team
| Agent | When (Toronto) | Job | Sends email? |
|---|---|---|---|
| Weekly issue | Mon 7:23 am | Reads councils, renders and sends the issue to subscribers and trial readers | Yes (subscribers only) |
| LT2 Window 2 watch | Mon 7:41 am | Watches the IESO for Window 2 changes, opens a PR | No |
| Daily outreach | Weekdays 1:37 pm | Cold email within the hard limits in `ops/outreach_task.md` | Yes (approved limits) |
| Weekly business review | Fri 2:43 pm | Finds the bottleneck, ships one improvement, reports | Report only |
| **Chief of staff (logistics)** | Weekdays 7:52 am | Checks every agent's health and fixes what it can, keeps the plan and scoreboard, answers routine warm replies itself (trials, factual questions, booking calls on Huxley's calendar), hands named contacts with published emails to outreach, and sends a short "Needs you" list (at most 3 items) | Yes, replies to prospects who wrote in; escalations stay drafts |
| **Social posts** | Tue 4:11 pm | 3–5 Bluesky posts a week, queued for the browser desk to publish; optional LinkedIn and Reddit drafts | Only to Huxley |
| **Link building** | Wed 3:17 pm | Researches 3–5 link prospects and drafts pitches in Gmail | Drafts only |
| **Expansion research** | Thu 7:26 pm | One sized, sourced memo a week on the path to $100k (new feed, province or tier). Prototypes a promising feed behind `enabled: false` and merges it if tests pass | Only to Huxley |
| **Browser desk** | Daily 8:13 pm, on Huxley's Mac | Works `ops/browser_queue.md`: publishes Bluesky posts, submits organizations' contact forms (e.g. the CiviCweb request), checks Search Console and GA4 | Only to Huxley, when something needs him |

**Owner directive (Nov 21): Huxley's intervention is a last resort.** Every agent tries to finish a task with its own tools first. Anything that needs a browser goes to `ops/browser_queue.md` for the browser desk. Still reserved for Huxley: passwords, 2FA codes and payment details; spending money; creating accounts; accepting terms; prices and Stripe; legal, contract or discount commitments; CAPTCHAs and bot checks; sending link-building pitches (one click each, from Gmail drafts); and his personal LinkedIn and Reddit. Agents also honour robots.txt and never edit scheduled tasks.

## Scoreboard (chief of staff updates weekly)
Paying subscribers · MRR · trial readers · calls booked · named contacts sent · cold emails sent · replies · councils read · items per issue · organic clicks.

## Update, Nov 24, 2026
- **Housing edition launched** (Huxley's decision): `housing` feed on, site/housing.html live, same $59/$249 Stripe links tagged `client_reference_id=housing`. The Monday issue agent produces both editions; outreach prospects housing buyers with template H; the market memo is in `ops/expansion/2026-11-23-housing.md` (base case ~$14k/month).
- **New agent: web designer**, Wednesdays and Sundays 1:29 pm. Ships one bold, measured site change per run, logged in `ops/design_log.md`.
- **Agents recreated** (chief of staff, social, link building, expansion) so their runs can push to GitHub; the old versions are paused.
- **Standing approvals (Huxley, Nov 24):** "an automatic yes to anything that will help us achieve our goals." What agents may now decide on their own, and the few things that still need Huxley, are in `ops/approvals.md`. The $990/month enterprise pilot is approved (template E).
- **SEO for housing (Nov 24; Semrush is being cancelled, so this data is final):** Semrush CA data in `docs/seo/housing_keywords_2026-11-24.csv`. The biggest openings are "ontario planning act" (1,000/mo, KD 23), "ontario land tribunal" (880, KD 24), "housing accelerator fund" (590), "bill 17 ontario" (480, KD 19), "development charges" (390), "olt decisions" (210, KD 18) and "bill 185" (210). 12 of them now tracked in Semrush position tracking (tag `housing`), plus competitors urbantoronto.ca, nrupublishing.com and altusgroup.com. Next: housing guides in radar/guides.py for OLT decisions, Bill 17/185/23, development charges and HAF/BFF (weekly review, web designer or chief of staff).

## Update, Nov 25, 2026
- **Enterprise pilot offered to the warm contact** (Blakes, Reena Goyal) by the chief of staff, as ops/approvals.md directs. Miller Thomson's planning group leader (Tara Piurko) is routed to outreach with template E.
- **First housing SEO guide live:** Ontario Land Tribunal matters on council agendas (`/guides/ontario-land-tribunal-council-agendas/`). Still to write: Bill 17/185/23, development charges, HAF/BFF.
- **Bluesky is blocked on an email verification** that only Huxley can complete (code in councilradaron@gmail.com); 6 posts are queued behind it.

## Update, Nov 26, 2026
- **Second housing SEO guide live:** development charges on council agendas (`/guides/development-charges-council-agendas/`, `dev_charges` in radar/guides.py), targeting "development charges" (390/mo). Built from 11 agenda items at 11 councils, Nov 3 to Dec 1. Still to write: Bill 17/185/23 and HAF/BFF.
- **Pipeline:** 19 named contacts prepared, 4 routed to outreach, 4 emailed; 0 replies beyond Blakes. Bluesky still waits on Huxley's email verification (4 posts queued; 2 time-sensitive ones expired). The subscriber sheet now has the `feed` column the Nov 30 housing issue needs.


## Update, Nov 27, 2026
- **Third housing SEO guide live:** the Housing Accelerator Fund on council agendas (`/guides/housing-accelerator-fund-council-agendas/`, `haf_at_council` in radar/guides.py), targeting "housing accelerator fund" (590/mo). Built from 6 agenda items at Markham, Mississauga, Kitchener, London and Tweed, Nov 3 to Dec 1. Still to write: Bill 17/185/23.
- **Enterprise pipeline:** two more land-use law groups routed for the $990 pilot (WeirFoulds, Goodmans), so template E now covers Blakes, Miller Thomson and these two. Pipeline: 22 named contacts, 6 routed, 7 emailed; 0 replies beyond Blakes. Bluesky still waits on Huxley's email confirmation click.

## Reset, Dec 10, 2026 (Huxley's chat: "start a project to get the first customer, then $100k/month")
Full plan with research and sources: the "Council Radar: first customer to $100k/month" doc in Huxley's artifacts.
- **What went wrong (Nov 16 to Dec 10):** 51 cold sends, 1 reply (thanks only), 0 trials, 0 calls. Most early sends
  went to role inboxes. Every Council Radar agent has been off since Nov 30 (focus moved to AI Visibility Fix), so no
  Monday issue has gone out since Nov 23 while the collector kept saving excerpts (54 energy, 253 housing documents
  since Nov 16, unread). Neither business has a sale.
- **Market check:** comparable monitoring tools charge far more than $59: Gnowit Municipal Live $500/month
  (700 Canadian municipalities, sold to GR firms), Hamlet team plans from about $1,000/month (US), Civic IQ
  $3,588 to $10,788/year at its starter and growth tiers (pre-RFP signals for vendors). NRU, the newsletter benchmark,
  is $409/year. Council Radar is priced like a newsletter but its best buyers buy monitoring.
- **New lead offer:** free one-page "new council report" for up to five named councils (ops/new_council_report.md).
  Six follow-up drafts in Gmail, one per named contact, waiting for Huxley to send.
- **Proposed (Huxley decides):** a pricing ladder with a $149 Watch, $499 Team and $990+ pilot tier; a one-time
  "LT2 Window 2 council readiness pack" for 5 councils; a third edition, Ontario Municipal Opportunities
  (pre-RFP signals for firms that sell to municipalities), started as a collect-only beta.
- **The bottleneck is founder time on calls and LinkedIn, not more agents.** Target by Dec 18: 6 follow-ups sent,
  1 call with Blakes, 25 LinkedIn notes, 2 reports delivered.

## Decision, Dec 10, 2026: Council Radar gets the next 30 days (to Jan 9, 2027)
Huxley delegated the call. Council Radar, because: the product already runs (150 councils daily, site, Stripe live);
it has the only warm reply (Blakes) and 9 named decision-makers contacted; the new-councils / LT2 Window 2 timing
is now; and its buyers pay $500 to $1,000+/month for comparable tools. AI Visibility Fix has sent nothing, still
lacks its domain, inbox and setup (its Dec 9 report), and sells into a crowded agency market. Its scheduled tasks are
already off; its Drive workspace is left untouched so it can restart later. Review on Jan 9 against the 30-day
targets: 10 new-council reports delivered, 5 calls, 2 paid.

LinkedIn: Huxley's free account allows only 3 personalized invitations a month, with notes of up to 200 characters.
December's 3 are used (Neoen, Dentons, Six Nations Group). For more, send invitations without notes, message
existing connections, or upgrade to Premium (a spending decision for Huxley).

## Update, Dec 14, 2026
- **First housing issue rendered** (73 items, 39 municipalities) plus energy (9 items); both went out as previews only, because the subscriber sheet has no subscribers or trial readers yet. Four days to the Dec 18 milestone: 0 paying, 0 trials, 0 calls, and no replies yet to the six Dec 10 follow-ups.
- **New-council report is now one command** (`tools/council_report.py`), so a reply naming councils gets its report the same morning.
- Still off since Nov 30: LT2 watch, social, link building, web designer and browser desk. Browser-desk rows (address checks, Bluesky) wait until Huxley turns it back on.

## Update, Dec 15, 2026
- **Three days to the Dec 18 milestone, and it is unlikely to be met:** 0 paying, 0 trials, 0 calls, 0 replies to the 20 emails
  sent Dec 10 and Dec 14. A sale this week can only come from a reply to those sends or to Blakes; every reply is answered the same morning.
- **The prospect pipeline was empty** (every prospect emailed or blocked, because cloud runs couldn't fetch firm sites).
  Fixed today: cloud runs can verify an address by fetching a URL that a domain-restricted WebSearch returned
  (ops/outreach_task.md), and `python tools/outreach_check.py --pipeline` shows how many prospects are ready. 4 ready for today's run.
- The Jan 9 review targets (10 reports, 5 calls, 2 paid) stand.


## Update, Dec 16, 2026
- **Two days to the Dec 18 milestone; it will very likely be missed:** 0 paying, 0 trials, 0 calls, and no replies to the 28 sends since Dec 10.
  The Jan 9 review targets (10 reports, 5 calls, 2 paid) stand. A sale before Jan 9 most likely comes from a law-firm pilot or a named planner, so the
  chief of staff now routes 2 to 3 named partners a day with a dated council hook (today Davies Howe, Osler, MHBC).
- **Fourth housing SEO guide live:** Bill 140 (Building Ontario Faster Act, 2026) on council agendas, 40 councils. Still to write: Bill 17/185/23.

## Update, Dec 17, 2026
- **The Dec 18 first-sale milestone will be missed:** 0 paying, 0 trials, 0 calls, 0 replies to the 32 logged sends since Dec 10. The Jan 9 review targets (10 reports, 5 calls, 2 paid) stand; the realistic first sale is a law-firm pilot or a team plan from a named partner who replies to a dated council hook.
- **Named routing keeps going at 2 to 3 law-firm partners a day** with bio-published emails (today Gowling WLG energy and municipal leads, Cassels municipal/planning co-chair). 4 named prospects are ready for today's outreach run.
- **New energy guide on the Hydro One Sudbury-Barrie transmission line** (23 councils, 26 meetings): first transmission content, which also tests demand for expansion candidate 2 (transmission) before any feed work.


- **Third edition live (expansion run, evening):** Data Centres & Large Loads, `site/data-centres.html`, same prices, Energy Stripe links tagged `client_reference_id=datacentres`. Volume is thin (9 meetings, 6 councils in 45 days), so sell teams and the $990 pilot, with Hamilton's January 12 pause motion as the hook. Details: `ops/expansion/2026-12-17-data-centres-launch.md`.

## Update, Dec 18, 2026
- **First-sale milestone missed.** 58 sales prospects emailed since Nov 16, 1 reply (thanks only), 0 trials, 0 calls. Of the 35 cold
  emails and follow-ups since Dec 10, none has had a reply yet, and 29 of them went out this week. The next checkpoint is Jan 9 (10 reports, 5 calls, 2 paid).
  With offices closing next week, most of that has to come from the Jan 4 to 8 follow-ups, so hitting 2 paid by then is unlikely.
- **Holiday pacing:** no follow-ups until Jan 4 and no sends at all Dec 23 to Jan 3 (ops/outreach_task.md). Each person gets one follow-up, ever.
- **Data centres edition has its first prospects and its SEO page.** Montcrest, and the planner who filed Prologis's application, are the
  sharpest fit we have found: a live dispute, at a council we read. Next hook: Hamilton's January 12 motion.
- **Question for the weekly review:** 88 emails and one reply points at the offer or deliverability, not volume. Worth testing before
  Jan 4: do our emails reach the inbox at law firms, and does the free new-council report work better as the first email than as the follow-up?
- **Weekly review answer (evening):** we can't see whether law firms' filters drop our mail, because nothing bounces when they do. What is
  known: 4 of 60 sales addresses bounced, one of them a Mimecast block, and we send from a free gmail.com address. A mailbox on
  getcouncilradar.ca is the standard remedy; it costs money, so it is with Huxley. On the offer: new housing and law-firm prospects get
  **template K (report first)** from Dec 21, judged after about 40 sends with `tools/outreach_stats.py`.

## Update, Dec 21, 2026
- **Last two sending days before the break (Dec 21 and 22).** The pipeline was empty again, so five named contacts are routed with the whole
  report-first email (template K) already written and checked: `outreach/ready/2026-12-21.md`. This is the first real test of K.
- **Still 0 paying, 0 trials, 0 calls, 1 reply** (Blakes, Nov 20). The Jan 9 review targets (10 reports, 5 calls, 2 paid) depend on the follow-ups
  that start Jan 4. Before then, Huxley decides on a paid mailbox for outreach (asked in the Dec 18 weekly review; it costs money, so it's his).
- **For Dec 23 to Jan 3** (no sending): verify addresses and write ready K emails for the first week of January, using January's agendas.

## Update, Dec 22, 2026
- **Last sending day before the holiday pause** (Dec 23 to Jan 3). Five more named law-firm contacts get report-first (K) emails this
  afternoon, at five councils not yet covered by a K email: Ottawa, London, Markham, Brampton and Hamilton. That makes 10 K emails in total. Still 0 replies to the 40 sales emails since Dec 10.
- **January restart is prepared.** `python tools/followups_due.py` lists the 37 people owed their one follow-up from Jan 4 (two runs
  at 20 a day), each with the council their first email was about; template Follow-up K brings one new item from that council.
  The Jan 9 review (10 reports, 5 calls, 2 paid) stands, but almost all of it now depends on replies to those follow-ups in the week of Jan 4.

## Update, Dec 23, 2026
- **Sending is paused until Jan 4.** No replies, trials or payments over the break so far; three auto-replies to the Dec 22 emails.
- **January is loaded:** 35 follow-ups due from Jan 4 (20 a run, Ursula Melinz held to Jan 5 by her auto-reply) and two new named K emails
  ready (`outreach/ready/2027-01-04.md`: Kagan Shastri for Oshawa, MHBC for Cambridge).
- **Most follow-ups have no fresh item yet:** 27 of the 35 councils have nothing newer than the first email, because councils barely met over
  the holidays. `python tools/followups_due.py` now shows this per person. On Jan 4, re-run it after the morning collect; where a council
  still has nothing, the A/B follow-up with a latest-issue item goes out rather than waiting, so the Jan 9 review still sees the replies.

## Update, Dec 24, 2026
- **Still paused until Jan 4; nothing came in over Dec 23 and 24** (no replies, trials or payments).
- **First week of January now has 4 finished named K emails** (Oshawa, Cambridge, Mississauga, Oakville) on top of the 35 follow-ups.
  `python tools/followups_due.py --today 2027-01-04` now also shows each council's next meeting, so the Jan 4 run can send the
  follow-ups whose council won't meet until mid-January without waiting.
- **Housing filter tightened and sample refreshed (expansion run, evening).** Four weeks of data: about 112 excerpts and 28 issue items a week; Committee of Adjustment boilerplate and repeat copies were a quarter of the reading. Now skipped, with no issue item lost. `site/housing.html` shows December items. Memo: `ops/expansion/2026-12-24-housing-follow-up.md`. Next expansion run: aggregates.

## Update, Dec 25, 2026
- **Still paused until Jan 4; nothing came in over the holiday** (no replies, trials or payments).
- **First week of January now has 5 finished named K emails** (Oshawa, Cambridge, Mississauga, Oakville, Guelph) on top of the 35 follow-ups. `python tools/outreach_gaps.py --untouched --feed housing` lists the busiest councils not yet used (St. Thomas, Collingwood, Haldimand, Lakeshore, Renfrew today), for the next named contacts.
- **Weekly review (afternoon):** the Jan 4 follow-ups are drafted by `python tools/agenda_watch.py draft`. Where a council has nothing new, the follow-up offers to send the planning items from its next dated meeting on a one-word "yes" (Follow-up W). "Yes" replies go in `outreach/agenda_watch.csv`; `python tools/agenda_watch.py due` says when to send.

## Update, Dec 28, 2026
- **Still paused until Jan 4; nothing came in over Dec 25 to 28** (no replies, trials or payments). The Dec 28 issue went out as previews only.
- **Jan 4 is now a copy-and-send day.** All 35 follow-ups in `outreach/followups/2027-01-04.md` are finished emails: 3 Follow-up K with a
  checked item, 10 Follow-up W (next-meeting offer), 22 new **Follow-up I** (one real item from the newest issue). The draft tool no longer
  offers a prospect their own application as news, and re-runs keep hand-written items (`outreach/followups/items.csv`).
- **Housing and home pages no longer count Perry, Georgia** as an Ontario council (178 meetings at 98 councils in 30 days, was 182 at 99).

## Update, Dec 29, 2026
- **Still paused until Jan 4; nothing came in over Dec 28 and 29** (no replies, trials or payments; Lerners' David Woodward is back today, follow-up stays Jan 4).
- **First week of January now has 7 finished named K emails** (two added today: Siskinds for Strathroy-Caradoc, Pallett Valo for Milton, both councils untouched) on top of the 35 follow-ups.
  `python tools/email_lint.py` now checks all of them before sending (links, footer, suppression, and whether a ready email's council has posted anything newer); all pass for Jan 4.
- **LinkedIn:** January's 3 personalized invitations are picked and fit the 200-character limit (`ops/linkedin_january.md`); Bruce Power's should go before Jan 7.

## Update, Dec 30, 2026
- **Still paused until Jan 4; nothing came in over Dec 29 and 30** (no replies, trials or payments).
- **First week of January now has 8 finished named K emails** (added: Cohen Highley's Joe Hoffer for St. Thomas, an untouched council, Jan 6 to 8) on top of the 35 follow-ups, plus Kim Mullin's follow-up at her new Davies Howe address (her first email hit a mailbox retired in a firm merger).
  `python tools/email_lint.py` now also lists colleagues at one firm so they go out on different days; `python tools/followups_due.py` lists anyone whose first email hit a retired mailbox.

## Update, Dec 31, 2026
- **Still paused until Jan 4; nothing came in over Dec 30 and 31** (no replies, trials or payments).
- **First week of January has 9 written named K emails** (added: Fogler Rubinoff's Joel Farber for Cobourg, an untouched council, Jan 6 to 8), on top of the 35 follow-ups and Kim Mullin's. Farber's is on HOLD until the browser desk reads his Cloudflare-protected address; `python tools/email_lint.py` now shows such emails as HOLD instead of failing.
- Finding named people with a published individual address is now the slow step: today's searches at Haldimand, Lakeshore and Thunder Bay found only general inboxes or non-planning lawyers.
- **Aggregates beta started (expansion run, evening).** `feeds.yaml` `aggregates:` collects excerpts from the next daily run, no issue sent. Text already saved for other feeds held 46 aggregate excerpts from 17 councils in 7 weeks, 5 of them site-specific (Huron Shores pit, Temiskaming Shores M3 rezoning, Thames Centre/Amrize OPA, North Grenville, Grey/Walker Duntroon). Base case $4,457/month. Hook: ARA overhaul comments due Jan 14. Launch check from Jan 14. Memo: `ops/expansion/2026-12-31-aggregates.md`.

## Update, Jan 1, 2027
- **Still paused until Jan 4; nothing came in over Dec 31 and Jan 1** (no replies, trials or payments; subscriber sheet empty).
- **Jan 4 follow-ups refreshed after the Dec 31 collect:** 5 of the 35 are now Follow-up K with a new item from the reader's own council (added today: Loopstra Nixon's Mark Joblin gets Pickering's Jan 11 planning committee agenda, SV Law's Eric Davis gets Kitchener's Jan 19 Committee of Adjustment agenda), 13 are W (next-meeting offer), 17 are I (latest-issue item). Re-run `python tools/agenda_watch.py draft` on Jan 4 after the collect; hand-written items stay.
- **First week of January now has 10 written named K emails** (added: McCarthy Tétrault's Michael Foderick for Newmarket, an untouched council, Jan 5 to 8). Two more named partners with bio-printed addresses are prepared and held until their colleagues' sequences close (Cassels/Caledon, WeirFoulds/Brantford).
- Jan 9 review targets (10 reports, 5 calls, 2 paid) stand; they now depend entirely on replies to the Jan 4 to 8 sends.
