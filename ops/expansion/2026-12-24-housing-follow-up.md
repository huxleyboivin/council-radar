# Housing follow-up: volume, noise, tighter filter

Date: 2026-12-24 · Option C (housing has 4+ weeks of excerpts) · Market memo: `2026-11-23-housing.md`.

## Measured, Nov 24 to Dec 20
Sources: `data/excerpts/*/housing__*.json` and `data/issues/2026-12-{14,21}-housing-findings.json`, with Perry, Georgia excluded.

- **Volume:** 447 excerpts, about 112 a week. By week: 130, 105, 135, then 77. They came from 105 councils and 224 meetings. Holiday: 15 from Dec 21 to 24.
- **Output:** 114 issue items from 54 municipalities, about 28 a week. The Dec 14 issue had 73 (three weeks of excerpts) and the Dec 21 issue had 41.
- **Signal:** 76 of the 224 meetings (34%) gave an item.

| Noise source | Excerpts | In meetings with an item |
|---|---|---|
| Committee of Adjustment meetings | 31 | 1 (Kingston, 480 units) |
| Only the OLT pattern, mostly appeal-rights notices | 24 | 1 |
| Only the site plan pattern | 11 | 0 |
| Only the subdivision pattern: s. 51(24) wording, deeming by-laws, "Registered Plan of Subdivision 2M-…" | 22 | 2 |
| Another copy of a document already saved (since Nov 16) | 103 of 589 | n/a |

Single-lot rezonings stay in: the 80 zoning-only excerpts sat in meetings that gave 25 items.

## Changed, from the next daily collect
1. `feeds.yaml` `ignore:` blanks six boilerplate phrases before matching. They include the OLT notices, s. 51(24) wording, deeming by-laws, plan numbers and "Ontario Psychiatric Association (OPA)" (5 excerpts). The context windows still come from the original text.
2. `narrow:`: at a Committee of Adjustment, only a minor variance with 10+ units or storeys counts.
3. `radar pending` hands over only the newest copy of each document (`older_copies_skipped`) for every edition.

Replayed on the four weeks: **447 to 333 documents to read (−25%)**, and **0 of the 76 item meetings lost**. Other editions are unchanged and nothing is re-scanned. Tests were added for all three changes.

## Sample and page
`samples/housing-sample.md` is now the "Week of December 21" sample: 16 items from 15 municipalities, all from December. New items include Kawartha Lakes (126 units approved) and Clarington (118 units kept moving 4-2, and a CIP reconsideration that failed 3-3 on Dec 21). Four inherited quotes didn't match their sources and are fixed. A new test checks every quote against the saved text. The `site/housing.html` sign was rebuilt from the new sample.

## Market and revenue
- **Buyers:** OHBA has 4,000 member companies [1], HCRA licenses 7,094 builders and vendors [2], and OPPI has 6,120 members [3].
- **MRR cases** (assumptions from the Nov 23 memo, unchanged):

| Case | MRR | Assumption |
|---|---|---|
| Low | $3,015 | 0.5% of HCRA licensees |
| Base | $14,125 | 1.8% of licensees, firms and consultancies |
| High | $43,620 | 5%, plus Toronto |

- **Actual:** $0 (`ops/scoreboard.md`). Template H: 0 replies from 22 people after 7+ days. Template K (10 people, Dec 21 and 22) is too new to judge (`tools/outreach_stats.py`). Distribution, not content, is the constraint.

## Risks
- A large variance at a Committee of Adjustment that states no unit count, or fewer than 10 storeys, is now skipped.
- The ignore phrases are English only.

## Next
- **Dec 28 issue:** confirm that `pending` hands over about 25% fewer documents. Spot-check the Ottawa and Kingston Committee of Adjustment agendas.
- **Next expansion run:** candidate 3, aggregates. Transmission is already matched by the energy feed and covered by the Sudbury-Barrie guide.

## Sources
[1] https://ohba.ca/about_ohba · [2] https://www.hcraontario.ca/wp-content/uploads/2026/08/Annual-Report-2025-26.pdf · [3] https://ontarioplanners.ca/wp-content/uploads/OPPI-2025_Annual-Report.Final_.pdf
