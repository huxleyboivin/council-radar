# Expansion memo: Aggregates, Pits & Quarries

Date: 2026-12-31 · Option B, candidate 3 · **GO for a collect-only beta** (`feeds.yaml` `aggregates:`, `enabled: false`, `collect: true`) · Launch check from Jan 14, 2027.

## Who buys, and how many
- **Producers.** There were 6,015 valid approvals at the end of 2022: 3,573 licences and 2,442 Crown permits. 172 Mt were extracted, and about 40 new approvals come each year [1]. OSSGA has "over 280" producer and supplier members [2].
- **Advisers:** planners, hydrogeologists and OLT lawyers. On Dec 1, North Grenville awarded Nethery Planning $93,420 for an aggregate policy review (our excerpt).
- **The other side.** TAPMO invited about 40 municipalities when it formed [3]. Residents' groups also count: West Grey refused to pause four pits near Durham [4].
- **Pool (assumption):** about 340 organizations, made up of OSSGA's 280 plus about 60 consultancies and law firms.

## What they pay today
- **OSSGA dues.** These cover "Monitoring and participation in Municipal Official Plans, by-laws and regulations" [5]. Dues are bundled and unpublished. This is the incumbent.
- **ConstructConnect.** $129–199 a month per seat, with no pit permitting data [6].
- **Free:** Pits and Quarries Online and ERO, provincial step only.

## Why now
The ARA overhaul (ERO 026-1112) doubles the Class B cap to 40,000 t a year, expands permit-by-rule, narrows public consultation and adds penalties. Comments are due Jan 14 [7]. Bruce County votes on its comments Jan 7.

## Already visible without the feed
Text saved around energy and housing hits already holds **46 aggregate excerpts: 19 meetings, 17 councils** (Nov 12 to Jan 7). At 13 of those councils, MNR's ARA proposal was on an agenda. The site-specific items:
- Huron Shores: "ARA Application, Dumond Aggregate Pit"
- Temiskaming Shores: rezoning from M1 to M3 (Mineral Aggregate Resource)
- Thames Centre: Amrize Canada's OPA O4-26, which takes land out of Extractive Industrial
- North Grenville: ZBA-09-26, which includes an Aggregate Resource Review
- Grey County: Walker's Duntroon Quarry NEPA PS-229-25

This is a floor: the feed's own patterns start with the next daily collect.

## Councils and platforms
- **Read now.** These councils are on eScribe, which we already read with robots.txt honoured: Caledon, Wellington, Milton, Hamilton, Halton Hills, Grey, West Grey, Erin, Norfolk, Kawartha Lakes, Cavan Monaghan, Clearview, North Grenville and Ottawa.
- **Gap.** These councils are on CivicWeb: Centre Wellington, Springwater, Severn, Zorra, Mono and Simcoe County (`data/platform_survey.yaml`).

## Cost
No new fetching, just 7 patterns. Assumed: 10–25 excerpts and 1 hour of editing a week. At launch, Housing's Stripe links get the tag `?client_reference_id=aggregates`.

## Revenue (MRR)
Assumptions, not a forecast; actual is $0.

| Case | Mix | MRR | Assumption |
|---|---|---|---|
| Low | 8 × $59 + 2 × $249 | $970 | 3% of the pool |
| Base | 25 × $59 + 8 × $249 + 1 × $990 | $4,457 | 10% of the pool, one pilot |
| High | 50 × $79 + 20 × $249 + 3 × $990 | $11,900 | 20%, plus municipalities |

## Risks
- **OSSGA already monitors municipalities.** Pitch consultants, lawyers and non-members first, and offer OSSGA data (candidate 5).
- **January's spike is the ERO letter, not applications.** Judge the beta on site-specific items only.
- **Crown permits, 41% of approvals, never reach a council** [1].
- **ARA changes may thin consultation**, but Planning Act OPAs and ZBAs still go to council.
- **CivicWeb gaps** in Wellington and Simcoe.

## Launch bar
2+ weeks of excerpts and 3+ site-specific items a week from 4+ councils. If the beta falls short, it becomes a Housing section instead.

## Sources
[1] https://www.auditor.on.ca/en/content/annualreports/arreports/en23/AR_mgmtaggregates_en23.pdf (p. 10) · [2] https://www.ossga.com/faq/ · [3] https://www.wellingtonadvertiser.com/aggregate-organization-expanding/ · [4] https://www.ctvnews.ca/london/article/bylaw-to-pause-gravel-pit-applications-denied-by-local-council/ · [5] https://www.ossga.com/multimedia/2026-06-30-155759-10630/ossga_membership_brochure_web.pdf · [6] https://www.constructconnect.com/pricing (via `2026-11-23-housing.md`) · [7] https://www.rocktoroad.com/ontario-unveils-proposed-aggregate-resources-act-changes-what-pits-and-quarries-need-to-know/
