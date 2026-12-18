# Launch note: Data Centres & Large Loads edition

Date: 2026-12-17 · Follows the GO memo `2026-11-26-data-centres.md` (buyers, competitors and their prices are there, not repeated here) · **LAUNCHED** under `ops/approvals.md`.

## Bar check
| Bar | Result |
|---|---|
| Memo says go | Yes, 2026-11-26 |
| 2+ weeks of collect-only data | 20 days (first excerpts Nov 27) |
| Sample: 5+ items, 4+ councils | 8 items, 6 councils, each quote tested against the saved agenda text |

## What the beta measured
- The feed flagged 12 documents from 8 meetings at 5 councils (Nov 24 to Dec 15, `data/radar.db`). One, Clearview, was a false positive: its agenda misnames Bill 140 as "Bill 40". Pattern fixed.
- Adding two items our other feeds saved earlier (North Grenville, Orangeville): 9 meetings, 6 councils in 45 days.
- That is about 2 to 3 meetings a week, **well under the memo's assumed 10 to 30 AI reads a week**. Three of the 8 sample items are Hamilton. None of the items is a specific site application yet.

## What changed since the memo
- The final Playbook came out Nov 30: a provincial assessment above 50 MW and a new rate class above 1 MW [1].
- Bill 158 had first reading Nov 30 and is at second reading [2]. A related regulatory posting closes Jan 21, 2027 [3]. Pattern added.
- Toronto approved a one-year pause on Dec 10 (5,000 m² and up); at least six Ontario municipalities now have temporary freezes [4].
- Hamilton, which rejected a pause 10-6 in July [5], takes a new motion to committee on Jan 12 [6]. That is the first sales hook.

## Revenue (MRR), revised down for volume
| Case | Mix | MRR | Assumption (pool of ~100 organizations, from the memo) |
|---|---|---|---|
| Low | 5 × $59 + 1 × $249 | $544 | 6 buyers; thin weeks put people off |
| Base | 10 × $59 + 6 × $249 + 1 × $990 | $3,074 | 17 buyers, one pilot |
| High | 20 × $59 + 10 × $249 + 2 × $990 | $5,650 | The memo's old base case; needs Toronto coverage |

These are assumptions, not a forecast: Council Radar has no paying subscriber yet.

## Risks
- **Thin weeks.** The page says so, and a quiet week still gets a short email. If January stays under 2 meetings a week, fold this into Energy as a section.
- **Coverage.** Toronto, Burlington and Sault Ste. Marie are not read, and three of the six rows on the page's board are theirs.
- **Shared Stripe product.** Checkout says "Ontario Energy" (disclosed on the page). Orders are told apart only by `client_reference_id=datacentres`. A dedicated product is Huxley's to create.
- **The board goes stale.** It is dated and hand-sourced; the Monday task owns it.

## Next
1. Outreach: template J, named authors of Playbook notes first, around the Jan 12 Hamilton motion.
2. Check Toronto's TMMIS robots.txt and document format; it would lift housing as well.
3. Next expansion run: transmission (candidate 2), with the Sudbury-Barrie line (23 councils, `ops/plan.md`) as the test case, or tightening housing now that it has 3+ weeks of excerpts.

## Sources
[1] https://www.mccarthy.ca/en/insights/blogs/canadian-energy-perspectives/ontario-finalizes-data-centre-playbook-and-proposes-new-rate-class-for-data-centres · [2] https://www.ola.org/en/legislative-business/bills/parliament-44/session-1/bill-158 · [3] https://www.poweradvisoryllc.com/reports/ontarios-updated-data-centre-playbook-new-costs-new-approvals-and-open-questions-saved-preview-template · [4] https://www.bnnbloomberg.ca/business/technology/2026/12/10/toronto-council-approves-one-year-moratorium-on-hyperscale-data-centres/ · [5] https://ca.news.yahoo.com/hamilton-councillor-nann-says-shell-193227441.html · [6] https://ward3hamilton.substack.com/p/ward-3-community-update-december-eaf
