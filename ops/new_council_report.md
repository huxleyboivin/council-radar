# Free "New council report" (lead offer, started 2026-12-10)

## Why
Ontario's councils elected Oct 26, 2026 took office Nov 15. LT2 Window 2 still requires a municipal
support resolution at proposal submission (IESO, targeted Q2 2027), so every energy developer and
energy lawyer must re-learn the councils that matter, fast. Land-use lawyers and planners face the same
reset on planning files. A one-page report per named council is a concrete, small, useful deliverable
that needs a reply to get, so it starts conversations instead of asking for money up front.

## The offer (as written in the Dec 10 follow-up drafts)
"If you name up to five councils, I'll send a free one-page report on what each new council has done on
energy [or planning] since being sworn in, plus their next meeting dates. No cost and no sign-up."

Drafts saved in Gmail on 2026-12-10, in each original thread (not sent; Huxley sends):
Boralex (Marnie Dawson), Kruger Energy (Jean-Robert Poulin), McCarthy Tetrault (Stephen Furlan),
Miller Thomson (Aaron Atcheson, energy; Tara Piurko, planning), WeirFoulds (Raj Kehar, planning).
These are each person's one permitted follow-up. Log them in outreach/log.csv (stage=followup) when sent.

## Fulfilling a request (chief of staff, same day)
1. For each named council: `python tools/outreach_check.py --coverage "<council>"`. If we don't read it
   (CiviCweb), say so and offer concierge coverage (ops/concierge.md); read its public agendas by hand only
   if Huxley agrees.
2. Draft it: `python tools/council_report.py "<council>" [--feed energy|housing]` prints every saved excerpt
   for that council since 2026-11-15 (centred on the matching item, with the source link) and the next 3
   meetings, skipping cancelled ones. Open each source document link and read the item itself before
   writing its status; the draft leaves "Status: TODO" for exactly that.
3. One page per council: council name; items since Nov 15 (date, meeting, item title, status in the
   document's own words: received / on agenda / recommended / decided, source link); any energy-siting
   protocol, CBA or support-resolution policy on file; next 3 council and planning meetings (site/cal/<slug>.ics).
   Never infer a vote or a stance that the document doesn't state.
4. Reply in the thread with the report as a PDF or plain text, plus one line: "If this is useful every week,
   the team plan is $249/month for five people, or I can set up the 60-day pilot ($990/month) with alerts
   within 24 hours." Offer a 15-minute call with Huxley (Calendar).
5. Log it in outreach/log.csv (stage=reply, notes: report sent, councils) and on the scoreboard.

## Measure
Replies naming councils / follow-ups sent. Target: 2 of 6. Report requests that turn into a call, then a paid plan.
