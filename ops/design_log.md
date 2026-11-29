# Design log

The web designer agent (Wednesdays and Sundays) ships one bold, measured site change per run and records it here.
Read this first so changes build on each other instead of repeating. Earlier design work (survey-plan hero, Start panel,
calculator, council pages, share cards, photos and motion) is in `ops/improvements.md` and `ops/design-spec.md`.

## 2026-11-25: Housing gets a front door, and the Start panel learns which edition you want

**What changed**
- `site/housing.html` (built by `samples/build_housing_html.py`) was a plain document page. It now opens with:
  - **A "Development proposal" notice sign**, the vernacular of Ontario development (the boards posted on sites under
    application). It shows the sample's largest real projects (Markham 987 homes, Mississauga 144, Barrie 125), one
    board at a time behind tabs, with the applications, committee and date, file number and a link to the council's own
    document. Parsed from `samples/housing-sample.md`, so it changes when the sample does. Clearly labelled as from our
    sample, with no city branding.
  - **A housing council lookup**: type a municipality and see how many council and committee meetings had housing items
    (OPAs, rezonings, subdivisions, OLT and so on) in the last 30 days and on posted agendas, the three most recent meeting
    names and dates, and the next meeting. Counts and meeting names only, never the item content (that stays for
    subscribers). Councils we don't read get the concierge offer. Each lookup adds the council to a list; "Start free
    with N councils" opens the Start panel pre-filled, and the sticky dock follows on mobile.
  - **A proof line and contents strip**: "planning items at 113 council and committee meetings across 69 of the 150
    councils we read" (computed from `data/excerpts/*/housing__*.json`), and the sample's sections with item counts as
    jump links.
  - A header with Energy / Housing edition switch and a "Start free" button. The uppercase kicker is gone.
- `radar tracker` now rebuilds housing.html on every deploy, so the counts stay current.
- **`site/start.js` (every page): the Start panel has an edition picker** (Energy projects / Land development &
  housing). Housing pages and any trial link whose subject says "Housing" open it in Housing. The trial email now says
  which edition ("...Council Radar, Land development & housing edition", subject ends "- Housing" or "- Energy").
  **Bug fixed:** before this, "skip the trial" in the panel on housing.html sent housing buyers to the *energy* Stripe
  links. In Housing it now uses the existing housing links with the existing `client_reference_id=housing` tag; energy
  behaviour and its `s_<councils>` tag are unchanged. Also fixed: panel text inputs overflowed the panel by a few pixels.
- New GA4 event `trial_request` (params: `edition`, `method` = mailto/gmail/outlook, `councils`) when someone presses a
  send button in the panel. `generate_lead` clicks are unchanged.

**Hypothesis.** Housing launched with a page that looked like a document, opened a trial panel that didn't mention
housing, and could charge housing buyers for the wrong product. A visitor who sees a real 987-unit proposal and their
own council's housing activity within one screen, and then a trial panel that names their edition, should request a
trial more often. The edition picker should also capture housing developers who land on the energy homepage.

**Files.** samples/build_housing_html.py, site/housing.html, site/start.js, radar/tracker.py, tests/test_radar.py.

**How to measure (GA4).**
- `generate_lead` events on page housing.html (method trial vs subscribe), week over week from Nov 24.
- New `trial_request` events, split by `edition`; watch for housing requests that start on index.html (picker working).
- Trial emails with subjects ending "- Housing"; Stripe sessions on the housing product (`client_reference_id=housing`).
- Engagement time on housing.html.

**Next to try.**
- Homepage: an edition choice above the fold (energy and housing developers both land there; housing is a footnote today).
- A housing share card (og image) with the notice sign, for LinkedIn posts aimed at planners and land-use lawyers.
- Per-council housing lines on council pages ("N meetings with housing items in the last 30 days").
- Link the OLT guide from housing.html, and the next housing guides (Bill 17/185, development charges, HAF) when written.

## 2026-11-29: The homepage becomes a two-edition front door

**What changed**
- `site/index.html` opens with an **edition switch** above the headline: *Energy projects* (solar, wind, storage and gas)
  or *Land development & housing* (rezonings, OPAs, subdivisions). Housing used to be one line under the fold of a page
  that asked "Where does your council stand on energy projects?". Choosing Housing retunes the whole page in place:
  - **Headline and lede**: "What is your council deciding on new housing?" Both versions are in the HTML; a tiny script in
    `<head>` sets `<html data-edition>` before paint (from `?edition=housing`, `#housing`, or the visitor's last choice in
    localStorage), and CSS shows one, so there is no flash or layout shift. Without JavaScript the page is the energy page
    as before and the switch is hidden.
  - **The survey plan redraws as a plan of subdivision** (`site/plan.js`, new `layer: "housing"`): the 10 councils with
    the most meetings carrying housing items in the last 30 days, each parcel cut into building lots along a new street,
    with a real count ("Markham, 7 meetings"), two shades split between the busiest and quietest shown, and a title block
    "PLAN OF HOUSING ACTIVITY, updated <build date>". The radar sweep replays once on the switch (reduced motion skips it).
  - **The council lookup card** shows housing counts (meetings with housing items, the three most recent meeting names and
    dates, next meetings with agenda links) and a locked line for what's in the email. Never the item content.
  - **Try chips** become the four busiest housing councils we read; the combobox shows "N housing meetings".
  - **CTAs**: the watchlist's "Start free with these councils" opens the Start panel in Housing; "Subscribe" and both
    pricing buttons switch to the existing housing Stripe links with their existing `client_reference_id=housing` tag.
    Back on Energy, the energy links and their `w_`/`p_` watchlist tags are restored exactly as before.
  - **Below the fold**: the LT2 clock hides; the "why", "who" and "how it works" copy switch to planning language; the
    example email shows the housing sample's three largest real proposals (Markham 987, Mississauga 144, Barrie 125
    homes), labelled as from the sample; the by-hand calculator's wording follows the edition.
  - **Pricing**: the two edition cards are now a picker ("Price this edition" / "Your edition") and a line says which
    edition the plans are for. Prices unchanged.
- `samples/build_housing_html.py`: `home_data()` + `inject_home()` write the housing counts and sample projects between
  `<!--HOUSINGDATA-->` markers in index.html each time housing.html is built (every deploy via `radar tracker`).
- New GA4 event `edition_select` (params `edition`, `location` = hero / pricing). Existing `generate_lead`, `trial_request`
  and click tracking unchanged; still one GTM-WGW5NBGR snippet.

**Hypothesis.** Most new outreach from Nov 25 to 27 went to housing prospects (7 of 10 initial emails) (planners, land-use lawyers, builders), and
any of them who type the domain or find us through a housing guide land on a page about energy support resolutions.
They had to spot one line of small print to learn there's a housing edition. A switch in the first screen that says
"this is for you too", followed by a plan of their own councils' housing activity, should raise housing trial requests
and Stripe clicks from the homepage, without costing energy visitors anything (Energy stays the default).

**Files.** site/index.html, site/plan.js, samples/build_housing_html.py, site/housing.html (rebuilt), tests/test_radar.py.

**How to measure (GA4).**
- `edition_select` events: share of homepage sessions that pick Housing, and from where (hero vs pricing).
- `trial_request` with `edition=housing` and `generate_lead` (method subscribe) on page index.html, week over week from
  Nov 29. Before this, housing leads could only start on housing.html.
- Stripe: housing-product sessions (`client_reference_id=housing`) whose referrer is the homepage.
- Landing page `index.html?edition=housing` (shareable link for housing posts and replies).

**Next to try.**
- Use `index.html?edition=housing` (or `#housing`) as the link in housing replies and Bluesky/LinkedIn posts.
- Housing share card (og image) for `?edition=housing`, drawn from the plan of subdivision.
- Housing lines on council pages ("N meetings with housing items in the last 30 days") so council-page visitors see both.
- A free housing calendar flag (meetings with housing items get a mark, as ⚡ does for energy).
