"""Evergreen guide pages at /guides/<slug>/ plus an index at /guides/.

Written for the searches energy developers, consultants and lawyers actually make ("ieso lt2", "lt2 rfp",
"ieso lt2 results", "solar farms in ontario", "municipal support resolution"), from public IESO tables and
reports. Every fact carries a source link. Built on every deploy (site/guides/ is gitignored) so the
council links and dates stay current. Update the data blocks below when the IESO posts new results or the
final Window 2 documents (expected Q1 2027).
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
from datetime import date
from pathlib import Path

from . import config
from .council_pages import _e, _shell

SITE_URL = config.SITE_URL

# --- Sources -------------------------------------------------------------------------------------------
S = {
    "w2_pres": ("IESO, LT2 RFP Window 2 community engagement presentation (July 8, 2026)",
                "https://ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp-community/lt2-rfp-window2-community-20260708-presentation.pdf"),
    "e1_table": ("IESO, LT2(e-1) final results with prices (May 8, 2026)",
                 "https://ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/energy/LT2e-1-Public-Result-Table-with-Prices-2026-05-08.pdf"),
    "e1_news": ("IESO news: 14 projects selected in the LT2 energy stream (April 10, 2026)",
                "https://ieso.ca/Sector-Participants/IESO-News/2026/04/April-9-IESO-Selects-14-Projects-Through-the-Long-Term-2-Request-for-Proposal-Energy-Stream"),
    "c1_table": ("IESO, LT2(c-1) final results with individual prices (July 13, 2026)",
                 "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/capacity/LT2c-1-20260702-Public-Result-Table-With-Individual-Prices.pdf"),
    "lt2_page": ("IESO, Long-Term 2 RFP page",
                 "https://www.ieso.ca/Sector-Participants/Resource-Acquisition-and-Contracts/Long-Term-2-RFP"),
    "ottawa_memo": ("City of Ottawa memo on the LT2 procurement (July 4, 2025)",
                    "https://documents.ottawa.ca/sites/default/files/2025%2007%2004%20Memo%20-%20Independent%20Electricity%20Systems%20Operator%20%28IESO%29%20Long%20term%202%20%28LT2%29%20Procurement_EN-AODA.pdf"),
    "ottawa_engage": ("City of Ottawa, IESO LT2 procurement process page",
                      "https://engage.ottawa.ca/independent-electricity-service-operator-ieso-long-term-2-lt2-procurement-process"),
    "amo_toolkit": ("AMO, Municipal Energy Procurement Toolkit (Summer 2025 revisions)",
                    "https://www.amo.on.ca/sites/default/files/assets/DOCUMENTS/Energy/2025/Energy-Procurement-Tool-Kit-Summer-2025-Revisions.pdf"),
    "amo_faq": ("AMO, Energy FAQs on LT2 (January 2025)",
                "https://www.amo.on.ca/sites/default/files/assets/DOCUMENTS/Energy/2025/-ENERGYFAQsonLT2January2025.pdf"),
    "amo_dev": ("AMO, Navigating Municipal Relations: a guide for energy developers (February 2025)",
                "https://amo.on.ca/sites/default/files/assets/DOCUMENTS/Energy/2025/BestPracticesforEnergyDevelopers_20250206Final.pdf"),
    "pembina": ("Pembina Institute, Power Playbook Part 2: Municipal Support Confirmation",
                "https://www.pembina.org/sites/default/files/2025-09/Power-Playbook-Pt2-MSC.pdf"),
    "ieso_form": ("IESO prescribed form: Evidence of Municipal Support (LLT)",
                  "https://ieso.ca/-/media/Files/IESO/Document-Library/long-lead-time/LLT-2026/LLTePFDraftMS100Evidence-of-Municipal-Support.pdf"),
    "taf": ("The Atmospheric Fund, Six Ontario municipalities shine with solar leadership (December 9, 2025)",
            "https://taf.ca/six-ontario-municipalities-shine-with-solar-leadership/"),
    "haldimand": ("Haldimand Press, Haldimand tightens rules for future energy project approvals",
                  "https://haldimandpress.com/haldimand-tightens-rules-for-future-energy-project-approvals/"),
    "richmondhill": ("City of Richmond Hill, staff report SRPBS.26.004 (April 1, 2026)",
                     "https://pub-richmondhill.escribemeetings.com/filestream.ashx?DocumentId=72776"),
    "selwyn": ("Township of Selwyn, Municipal Support Resolution protocol (By-law 2025-049)",
               "https://www.selwyntownship.ca/media/ummlaj4s/selwyn-msr-protocol-final.pdf"),
    "puslinch": ("Wellington Advertiser, Brighter days may be ahead for solar farm project",
                 "https://www.wellingtonadvertiser.com/brighter-days-may-be-ahead-for-solar-farm-project/"),
    "minto": ("Wellington Advertiser, Minto residents hear concerns about proposed wind turbines",
              "https://www.wellingtonadvertiser.com/minto-residents-hear-concerns-about-proposed-wind-turbines/"),
    "wellesley": ("Observer, Mixed reviews for a Wellesley wind turbine proposal",
                  "https://www.observerxtra.com/mixed-reviews-for-a-wellesley-wind-turbine-proposal-still-in-its-early-stages/"),
    "shuniah": ("Energy-Storage.news, Ontario municipality denies support for 3.2GWh BESS project",
                "https://www.energy-storage.news/ontario-municipality-denies-support-for-3-2gwh-bess-project-ahead-of-looming-ieso-rfp-deadline/"),
    "elora": ("Township of Centre Wellington, planning report on the Elora BESS",
              "https://www.centrewellington.ca/media/fg5jxhak/planning-report_elora-bess.pdf"),
    "canrea_lt1": ("CanREA, members successful in Ontario energy storage RFP (May 9, 2024)",
                   "https://renewablesassociation.ca/canrea-members-successful-in-ontario-energy-storage-rfp/"),
    "elt1": ("IESO, E-LT1 RFP selected proponents (September 18, 2023)",
             "https://www.IESO.ca/-/media/Files/IESO/Document-Library/long-term-rfp/ELT1-RFP-Selected-Proponents.pdf"),
    # Nuclear
    "cnsc_dnnp": ("Canadian Nuclear Safety Commission, Darlington New Nuclear Project",
                  "https://www.cnsc-ccsn.gc.ca/eng/reactors/new-reactor-power-plant-projects/new-reactor-power-plant-facilities/darlington-new-nuclear-project/"),
    "power_dnnp": ("POWER Magazine, Ontario authorizes OPG to start construction of first commercial SMR (May 2025)",
                   "https://www.powermag.com/ontario-authorizes-opg-to-start-construction-of-first-commercial-nuclear-smr"),
    "iaac_wes": ("Impact Assessment Agency of Canada, New Nuclear at Wesleyville information session (April 2026)",
                 "https://aeic-iaac.gc.ca/050/documents/p89802/165949E.pdf"),
    "iaac_wes_notice": ("Impact Assessment Agency of Canada, New Nuclear at Wesleyville public notice (January 12, 2026)",
                        "https://iaac-aeic.gc.ca/050/evaluations/document/164781"),
    "opg_wes_letter": ("OPG, Wesleyville community letter (spring 2026)",
                       "https://www.opg.com/documents/wesleyville-community-letter-spring-2026-pdf/"),
    "ans_wes": ("American Nuclear Society, Agreement signed to bring new nuclear to Port Hope (February 17, 2026)",
                "https://www.ans.org/news/2026-02-17/article-7760/agreement-signed-to-bring-worlds-largest-nuclear-station-to-port-hope-ontario/"),
    "bnn_wes": ("BNN Bloomberg, Port Hope's radioactive past fuels pushback against proposed nuclear reactor (August 21, 2026)",
                "https://www.bnnbloomberg.ca/business/2026/08/21/port-hopes-radioactive-past-fuels-pushback-against-proposed-nuclear-reactor/"),
    "cnsc_bruce": ("Canadian Nuclear Safety Commission, Bruce C Nuclear Project",
                   "https://www.cnsc-ccsn.gc.ca/eng/reactors/new-reactor-power-plant-projects/new-reactor-power-plant-facilities/bruce-c-nuclear-project/"),
    "iaac_bruce": ("Impact Assessment Agency of Canada, Bruce C Nuclear Project registry page",
                   "https://www.iaac-aeic.gc.ca/050/evaluations/proj/88771"),
    "iaac_bruce_dec": ("Impact Assessment Agency of Canada, Bruce C notice of impact assessment decision (December 20, 2024)",
                       "https://iaac-aeic.gc.ca/050/evaluations/document/160141"),
    "ieso_w1_overview": ("IESO, Results of the Long-Term 2 Window 1 energy stream (April 2026)",
                         "https://www.ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/LT2-W1-results-overview.pdf"),
    # Wind
    "ieso_apr21": ("IESO, LT2 RFP Window 2 engagement presentation (April 21, 2026)",
                   "https://www.ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp/lt2-rfp-20260421-Presentation.pdf"),
    "ieso_llt_jun": ("IESO, Long Lead-Time RFP community engagement presentation (June 24, 2026)",
                     "https://www.ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp-community/llt-community-20260624-presentation.pdf"),
    # Agriculture and agrivoltaics
    "omafa_23": ("OMAFA, Guidelines for the LT2 AIA Components Two and Three Requirement",
                 "https://ieso.ca/-/media/Files/IESO/Document-Library/long-term-rfp/lt2-rfp-Guidelines-for-the-LT2-AIA-Components-Two-and-Three-Requirement.pdf"),
    "ieso_aia_qa": ("IESO, Q&A on the LT2 Agricultural Impact Assessment (November 2024)",
                    "https://ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp/lt2-rfp-AIA-Q-and-A-revised-for-20241126.pdf"),
    "amo_lt2req": ("AMO, LT2 steps and requirements for municipalities",
                   "https://www.amo.on.ca/sites/default/files/assets/DOCUMENTS/Energy/2025/LT2%20Requirements%20for%20Municipalities%20Final.pdf"),
    # Integrated Energy Plan and the IESO
    "iep_page": ("Ontario, Energy for Generations: Ontario's Integrated Plan to Power the Strongest Economy in the G7",
                 "https://ontario.ca/page/energy-generations"),
    "iep_oic": ("Ontario, Order in Council 801/2025 approving the Integrated Energy Plan (June 11, 2025)",
                "https://www.ontario.ca/orders-in-council/oc-8012025"),
    "iep_ieso_dir": ("Ontario, Minister's Directive to the IESO implementing the Integrated Energy Plan (O.C. 803/2025)",
                     "https://www.ontario.ca/page/schedule-order-council-8032025"),
    "iep_ieso_news": ("IESO, Ontario's Integrated Energy Plan outlines new actions (June 12, 2025)",
                      "https://ieso.ca/Sector-Participants/IESO-News/2025/06/Ontarios-Integrated-Energy-Plan-Outlines"),
    "blakes_iep": ("Blakes, Ontario releases Energy for Generations (June 17, 2025)",
                   "https://www.blakes.com/insights/ontario-releases-energy-for-generations-the-province-s-inaugural-integrated-energy-plan/"),
    "torys_iep": ("Torys, Ontario's Integrated Energy Plan: priorities for the next 25 years (July 3, 2025)",
                  "https://www.torys.com/our-latest-thinking/publications/2025/07/on-integrated-energy-plan"),
    "mccarthy_iep": ("McCarthy Tétrault, Planning for Power: overview of Ontario's Integrated Energy Plan",
                     "https://www.mccarthy.ca/en/insights/blogs/canadian-energy-perspectives/planning-for-power-overview-of-ontario-s-integrated-energy-plan"),
    "ngps_ero": ("Environmental Registry of Ontario, Natural Gas Policy Statement (ERO 019-9501)",
                 "https://ero.ontario.ca/node/13353"),
    "mep_ero": ("Environmental Registry of Ontario, Review of the Municipal Energy Plan grant program",
                "https://ero.ontario.ca/node/16241"),
    "ola_estimates": ("Legislative Assembly of Ontario, Standing Committee on the Interior: Ministry of Energy and Mines estimates (September 29, 2026)",
                      "https://www.ola.org/en/legislative-business/committees/interior/parliament-44/transcripts/committee-transcript-2026-sept-29"),
    "oic_rae": ("Ontario, Order in Council 1281/2026 (September 10, 2026)",
                "https://www.ontario.ca/orders-in-council/oc-12812026"),
    "ieso_municipal": ("IESO, LT2 RFP webinar for Indigenous communities and municipalities (July 17, 2025)",
                       "https://www.ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp-community/lt2rfp-community-20250717-presentation-municipal-session.pdf"),
    "ieso_corp": ("IESO, Corporate IESO: regulatory accountability", "https://ieso.ca/Corporate-IESO"),
    "elec_act": ("Electricity Act, 1998 (Ontario)", "https://www.ontario.ca/laws/statute/98e15"),
    "dbrs_ieso": ("Morningstar DBRS, Independent Electricity System Operator issuer profile",
                  "https://dbrs.morningstar.com/issuers/6599/independent-electricity-system-operator"),
    "opg_smr": ("OPG, OPG ready to begin building North America's first small modular reactor (May 2025)",
                "https://www.opg.com/story/opg-ready-to-begin-building-north-americas-first-small-modular-reactor"),
    "opg_newnuclear": ("OPG, Darlington New Nuclear Project", "https://opg.com/newnuclear"),
    "cbc_smr": ("CBC News, Ontario set to begin construction of Canada's 1st mini nuclear power plant (May 2025)",
                "https://www.cbc.ca/lite/story/1.7529338"),
    "opg_wes_council": ("OPG, Exploring new nuclear in Port Hope: council update (April 21, 2026)",
                        "https://www.opg.com/documents/wesleyville-presentation-to-port-hope-council-april-2026-pdf/"),
    "agv_canada": ("Agrivoltaics Canada, response to Ontario's Affordable Energy Future (December 2024)",
                   "https://ero.ontario.ca/public/public_uploads/2024-12/Agrivoltaics%20Canada%20-%20Response%20to%20Ontario%27s%20Affordable%20Energy%20Future.pdf"),
    "ieso_llt_page": ("IESO, Long Lead-Time RFP (schedule and documents, read November 24, 2026)",
                      "https://www.ieso.ca/Sector-Participants/Resource-Acquisition-and-Contracts/Long-Lead-Time-RFP"),
    "ieso_llt_guide": ("IESO, Long Lead-Time RFP Municipal Guide (Version 1, May 6, 2026)",
                       "https://ieso.ca/-/media/Files/IESO/Document-Library/engage/long-term-rfp-community/llt-community-Municipal-Guide.pdf"),
    "dentons_llt": ("Dentons, IESO's Long Lead-Time RFP: from engagement to active procurement (May 13, 2026)",
                    "https://www.mondaq.com/canada/renewables/1794320/iesos-long-lead-time-request-for-proposals-from-engagement-to-active-procurement"),
    "essnews_bluewater": ("ESS News, Agricultural issues behind recent rejection of Canadian CAES project (September 9, 2026)",
                          "https://www.ess-news.com/2026/09/09/agricultural-issues-behind-recent-rejection-of-canadian-caes-project-says-official/"),
}

# --- IESO LT2 Window 1 results (final tables) ------------------------------------------------------------
# (municipality as the IESO lists it, council page name if we have one, project, proponent, source, MW, zone, price)
ENERGY_W1 = [
    ("Crown land", None, "Dunns Valley Solar", "Dunns Valley Solar Inc.", "Solar", 200.00, "Northeast", 71.74),
    ("Unorganized District of Thunder Bay (Crown land)", None, "Northern Breeze Wind Project", "Northern Breeze Wind Project Inc.", "Wind", 200.00, "Northwest", 94.95),
    ("Unincorporated territory, Rainy River District", None, "CarbonFree Fort Frances", "CarbonFree Fort Frances Ltd.", "Solar", 167.20, "Northwest", 83.95),
    ("Unincorporated territory, Algoma District", None, "CarbonFree Kynoch", "CarbonFree Kynoch Ltd.", "Solar", 154.00, "Northeast", 86.95),
    ("Township of Sables-Spanish Rivers", None, "Massey Solar", "Massey Solar Inc.", "Solar", 141.25, "Northeast", 93.75),
    ("Township of Chapple", None, "CarbonFree Rainy River", "CarbonFree Rainy River Ltd.", "Solar", 60.00, "Northwest", 99.90),
    ("Town of Fort Frances", None, "Fort Frances Solar", "Fort Frances Solar LP", "Solar", 57.20, "Northwest", 94.88),
    ("Unincorporated territory, District of Timiskaming", None, "Paradis Bay Solar", "Neoen Ontario Solar 3 Inc.", "Solar", 50.00, "Northeast", 96.51),
    ("City of Timmins", None, "Timmins Mountjoy Solar Project", "Timmins Mountjoy Solar LP", "Solar", 23.90, "Northeast", 97.50),
    ("County of Prince Edward", None, "Elmbrook Agrivoltaics", "Elmbrook Agrivoltaics Inc.", "Solar", 19.20, "East", 89.72),
    ("Municipality of West Grey", "Municipality of West Grey", "Cedar Agrivoltaics", "Hanover Agrivoltaics Inc.", "Solar", 17.60, "Southwest", 89.50),
    ("Township of Chatsworth", "Township of Chatsworth", "Chatsworth Solar Project", "Numbered Ontario corporation", "Solar", 15.75, "Southwest", 98.75),
    ("Township of Drummond/North Elmsley", None, "Golden Leaf Agrivoltaics", "Golden Leaf Agrivoltaics Inc.", "Solar", 9.00, "East", 94.50),
]
CAPACITY_W1 = [
    ("Town of Greater Napanee", None, "Napanee Battery Energy Storage System Phase 2", "Napanee BESS Phase 2 Inc.", "Battery storage", 300.00, "East", 527.20),
    ("Unincorporated territory, District of Kenora", None, "Eagle Lake Power Reserve", "Neoen Ontario BESS 2 Inc.", "Battery storage", 190.00, "Northwest", 580.50),
    ("Norfolk County", "County of Norfolk", "Simcoe Battery Project", "Simcoe Battery Project GP Inc.", "Battery storage", 150.00, "Southwest", 614.47),
]

GUIDE_CSS = """
.prose{max-width:46rem}.prose p,.prose li{max-width:44rem}
.prose h2{margin-top:2.2rem}.prose h3{font:700 1.05rem/1.35 "Public Sans",sans-serif;color:var(--ink);margin:1.4rem 0 .3rem}
.tbl{width:100%;border-collapse:collapse;font-size:.92rem;margin:.6rem 0 1rem}
.tbl th,.tbl td{text-align:left;padding:.5rem .55rem;border-bottom:1px solid var(--line);vertical-align:top}
.tbl th{font-weight:700;color:var(--ink);background:var(--mist)}.tbl td.n,.tbl th.n{text-align:right;white-space:nowrap}
.scroll{overflow-x:auto}.tbl .m{display:block;color:var(--muted);font-size:.84rem}
.keyfacts{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.7rem;margin:1rem 0 1.4rem}
.sources{font-size:.88rem;color:var(--muted)}.sources li{margin:.25rem 0}
.cta{background:var(--ink);color:#C9D4E6;border-radius:12px;padding:1.2rem 1.3rem;margin:2rem 0}.cta strong{color:#fff}
.cta .btn{margin:.6rem .6rem 0 0}.cta .btn.primary{background:#fff;color:var(--ink);border-color:#fff}.cta .btn.secondary{background:transparent;color:#fff;border-color:#8FA3C3}
.guides{list-style:none;padding:0;margin:0}.guides li{padding:1rem 0;border-bottom:1px solid var(--line)}
.guides a{font-weight:700;font-size:1.1rem}.guides p{margin:.2rem 0 0;color:var(--muted)}
"""


def councils_read() -> int:
    """Councils the daily run reads (data/health.json), so the pages never overstate it."""
    try:
        return int(json.loads((config.ROOT / "data" / "health.json").read_text())["municipalities_configured"])
    except (OSError, ValueError, KeyError):
        return 149


def _src(*keys: str) -> str:
    return " ".join(f'<a href="{_e(S[k][1])}" rel="nofollow">[source]</a>' for k in keys)


def _sources(*keys: str) -> str:
    items = "".join(f'<li><a href="{_e(S[k][1])}" rel="nofollow">{_e(S[k][0])}</a></li>' for k in keys)
    return f'<h2>Sources</h2><ul class="sources">{items}</ul>'


def _cta(root: str, councils: str = "") -> str:
    return (f'<div class="cta"><p><strong>Know where each council stands before you submit.</strong> Council Radar reads the agendas, '
            f'staff reports and minutes of {councils_read()} Ontario councils every morning and sends one email each Monday: support requests, '
            f'decisions, new rules and zoning changes, each with a source link.</p>'
            f'<a class="btn primary" href="mailto:councilradaron@gmail.com?subject=Free%20trial%20issue" data-start data-councils="{_e(councils)}">Get a free trial issue</a>'
            f'<a class="btn secondary" href="{root}sample.html">Read a sample issue</a></div>')


def _muni(name: str, page_name: str | None, slugs: dict[str, str], root: str) -> str:
    slug = slugs.get(page_name or name)
    return f'<a href="{root}councils/{slug}/">{_e(name)}</a>' if slug else _e(name)


def _page(slug: str, title: str, desc: str, h1: str, lede: str, body: str, today: date, root: str = "../../",
          crumb: str | None = None, faq: list[tuple[str, str]] | None = None) -> str:
    canonical = f"{SITE_URL}guides/{slug}/"
    crumbs = (f'<p class="crumbs"><a href="{root}index.html">Home</a> › <a href="{root}guides/">Guides</a> › {_e(crumb or h1)}</p>')
    main = (f'<main class="prose">{crumbs}<h1>{_e(h1)}</h1><p class="lede">{lede}</p>'
            f'<p class="crumbs">Updated {today.strftime("%B %-d, %Y")} · From public IESO and municipal records</p>{body}</main>')
    graph = [{"@type": "Article", "headline": h1, "description": desc, "dateModified": today.isoformat(),
              "author": {"@type": "Organization", "name": "Council Radar"}, "mainEntityOfPage": canonical},
             {"@type": "BreadcrumbList", "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": "Council Radar", "item": SITE_URL},
                 {"@type": "ListItem", "position": 2, "name": "Guides", "item": SITE_URL + "guides/"},
                 {"@type": "ListItem", "position": 3, "name": crumb or h1, "item": canonical}]}]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    html_ = _shell(title, desc, canonical, root, main, {"@context": "https://schema.org", "@graph": graph},
                   image=SITE_URL + "og/home.png")
    return html_.replace("</style>", GUIDE_CSS + "</style>", 1)


def _faq_html(faq: list[tuple[str, str]]) -> str:
    return "<h2>Common questions</h2>" + "".join(f"<h3>{_e(q)}</h3><p>{_e(a)}</p>" for q, a in faq)


# --- Pages -----------------------------------------------------------------------------------------------

def lt2_window_2(today: date, slugs: dict, timeline: dict | None) -> str:
    root = "../../"
    rows = [("Final LT2 Window 2 RFP and contract posted", "Q1 2027"),
            ("Pre-engagement with each municipality", "Before submission; in Window 1, at least 60 days before proposals were due"),
            ("Final Deliverability Guidance", "By July 2027"),
            ("Proposals due, each with municipal support", "Q2/Q3 2027"),
            ("Contracts awarded", "Q1 2028"),
            ("Projects in commercial operation", "2032")]
    table = "".join(f"<tr><td>{_e(a)}</td><td>{_e(b)}</td></tr>" for a, b in rows)
    faq = [("When are LT2 Window 2 proposals due?",
            "The IESO's July 2026 timeline puts proposal submission in Q2/Q3 2027, after the final RFP in Q1 2027. Dates are approximate until the final documents are posted."),
           ("Does LT2 Window 2 still need municipal support?",
            "Yes. The IESO says the mandatory municipal support requirement isn't expected to change for any Window 2 proposal, including repowering. Proponents must have the Municipal Support Confirmation before they submit."),
           ("Can existing wind and solar farms bid in Window 2?",
            "Yes, for the first time. Window 2 allows repowering of existing facilities over 1 MW that meet the IESO's eligibility paths, for new 20-year contracts."),
           ("What is the IESO, and is it part of the government?",
            "The Independent Electricity System Operator runs Ontario's grid and buys new supply through procurements like LT2. It's a "
            "not-for-profit corporation set up under the Electricity Act, 1998, under the jurisdiction of Ontario's Minister of Energy. "
            "The Act says it isn't a Crown agent, but the province appoints its board and the minister can issue it directives.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>Q2/Q3 2027</strong><span>proposals due, approximate</span></div>
<div class="stat"><strong>1–3 TWh</strong><span>preliminary energy target</span></div>
<div class="stat"><strong>Mandatory</strong><span>municipal support at submission</span></div>
</div>
<p>LT2 Window 2 is the second round of the IESO's Long-Term 2 procurement, which offers 20-year contracts for new electricity supply in Ontario. The key difference from most procurements: <strong>no project on municipal land can bid without a support resolution from that council</strong>, and the councils elected on October 26, 2026 will make those decisions. {_src("w2_pres")}</p>

<h2>Window 2 timeline</h2>
<p>The IESO's dates are approximate and depend on Ministry direction and the final postings. {_src("w2_pres")}</p>
<div class="scroll"><table class="tbl"><thead><tr><th>Milestone</th><th>Expected</th></tr></thead><tbody>{table}</tbody></table></div>
<p>Stakeholders asked for at least 6 months between the final Deliverability Guidance and the proposal deadline. On the current schedule those two dates are close together, so the deadline may move. {_src("w2_pres")} Add the dates to your calendar: <a href="{root}cal/lt2-window-2.ics">Window 2 calendar feed</a>.</p>

<h2>What's changing from Window 1</h2>
<ul>
<li><strong>A bigger energy target.</strong> The preliminary target is 1–3 TWh. It rises to cover Window 1's shortfall of about 628 GWh, left when one selected proponent didn't sign its contract. {_src("w2_pres")}</li>
<li><strong>Repowering is allowed.</strong> Existing facilities over 1 MW can rebuild or upgrade and compete for a new 20-year contract, if they meet one of two eligibility paths tied to their current contracts and years in service. {_src("w2_pres")}</li>
<li><strong>Location points.</strong> Window 1 gave rated points to Northern Ontario sites. The IESO is exploring more northern capacity, and points for projects on circuits with spare transmission capacity or a local system benefit. {_src("w2_pres")}</li>
<li><strong>Domestic content.</strong> Window 2 will likely let proponents commit to Canadian sourcing for up to a 3% reduction in evaluated price, as in the Long Lead-Time RFP. {_src("w2_pres")}</li>
<li><strong>Agricultural land.</strong> Ground-mounted solar remains barred from prime agricultural areas, and the IESO is reviewing how the Agricultural Impact Assessment applies to repowered sites. {_src("w2_pres", "ottawa_memo")}</li>
</ul>

<h2>What isn't changing: municipal support</h2>
<p>The mandatory municipal support requirement applies to every Window 2 proposal, including repowering. Proponents are responsible for working with the local municipality, including on what the 2026 election means for timing, and must have the Municipal Support Confirmation before they submit. {_src("w2_pres")} A project without its municipality's support at submission isn't eligible for a contract. {_src("ottawa_memo")}</p>
<p>Developers can start talking to municipalities before the final RFP is posted. {_src("w2_pres")} In practice, that means getting on new councils' agendas in the first months of 2027. See <a href="{root}guides/municipal-support-resolution/">how municipal support resolutions work</a> and <a href="{root}guides/where-ontario-councils-stand/">where Ontario councils stand</a>.</p>

<h2>How Window 1 went</h2>
<p>The energy stream ended with 13 contracts, 12 solar and 1 wind, for 2.37 TWh a year, against a 3.0 TWh target. The capacity stream met its 600 MW target with 640 MW of battery storage in 3 contracts. Both streams were heavily oversubscribed: about 4 times in energy and 12 times in capacity. {_src("w2_pres")} See every project and its municipality: <a href="{root}guides/lt2-window-1-results/">LT2 Window 1 results by municipality</a>.</p>

<h2>Who runs LT2: the IESO</h2>
<p>The IESO is a not-for-profit corporate entity established under the Electricity Act, 1998, under the jurisdiction of Ontario's Minister of Energy; the Ontario Energy Board sets its fees and licences. {_src("ieso_corp")} The Act states that the IESO isn't a Crown agent {_src("elec_act")}, and the province appoints its board of directors. {_src("dbrs_ieso")} The minister directs it through formal directives: the LT2 procurement itself started with one. See <a href="{root}guides/ontario-integrated-energy-plan/">Ontario's Integrated Energy Plan</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("w2_pres", "lt2_page", "ottawa_memo", "ieso_corp", "elec_act", "dbrs_ieso")}"""
    return _page("lt2-window-2", "IESO LT2 Window 2 (2027): dates, rules and municipal support",
                 "LT2 Window 2 timeline, what's changing from Window 1 (repowering, targets, domestic content) and why every proposal still needs council support. Updated from IESO documents.",
                 "IESO LT2 Window 2: dates, rules and municipal support",
                 "When LT2 Window 2 proposals are due, what's new compared with Window 1, and why each Ontario council's support decides which projects can bid.",
                 body, today, crumb="LT2 Window 2", faq=faq)


def _results_table(rows, slugs, root, unit: str) -> str:
    out = []
    for muni, page, project, prop, tech, mw, zone, price in rows:
        out.append(f"<tr><td>{_muni(muni, page, slugs, root)}</td><td>{_e(project)}<br><span class='m'>{_e(prop)}</span></td>"
                   f"<td>{_e(tech)}</td><td class='n'>{mw:,.2f}</td><td>{_e(zone)}</td><td class='n'>${price:,.2f}</td></tr>")
    return (f'<div class="scroll"><table class="tbl"><thead><tr><th>Municipality or location</th><th>Project and proponent</th>'
            f'<th>Type</th><th class="n">MW</th><th>Zone</th><th class="n">{unit}</th></tr></thead><tbody>{"".join(out)}</tbody></table></div>')


def lt2_window_1_results(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    e_mw = sum(r[5] for r in ENERGY_W1)
    north = sum(r[5] for r in ENERGY_W1 if r[6] in ("Northwest", "Northeast"))
    south = [r for r in ENERGY_W1 if r[6] not in ("Northwest", "Northeast")]
    c_mw = sum(r[5] for r in CAPACITY_W1)
    in_muni = [r for r in ENERGY_W1 + CAPACITY_W1 if r[0].startswith(("Township", "Town", "City", "County", "Municipality", "Norfolk"))]
    faq = [("How many projects won LT2 Window 1?",
            f"{len(ENERGY_W1)} energy projects ({e_mw:,.1f} MW, 12 solar and 1 wind) signed contracts in the energy stream, and "
            f"{len(CAPACITY_W1)} battery storage projects ({c_mw:,.0f} MW) won the capacity stream."),
           ("Which municipalities host LT2 Window 1 projects?",
            "Municipalities named in the IESO's final tables include " + ", ".join(sorted({r[0] for r in in_muni})) +
            ". Several northern projects are on Crown land or unincorporated territory."),
           ("What did LT2 Window 1 projects cost?",
            "The IESO reports a weighted average of $88.84/MWh for the energy stream and $563.48/MW-business day for the capacity stream.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{len(ENERGY_W1)}</strong><span>energy contracts, {e_mw:,.1f} MW</span></div>
<div class="stat"><strong>{len(CAPACITY_W1)}</strong><span>battery contracts, {c_mw:,.0f} MW</span></div>
<div class="stat"><strong>{north / e_mw:.0%}</strong><span>of energy MW in the north</span></div>
</div>
<p>Every LT2 Window 1 contract went to a project with at least 50% Indigenous participation, and most of the energy capacity went north. In the south, only {len(south)} small solar projects won, each under 20 MW, in {", ".join(_muni(r[0], r[1], slugs, root) for r in south)}. {_src("e1_table", "c1_table")}</p>

<h2>Energy stream (LT2(e-1)): solar and wind</h2>
<p>In April 2026 the IESO offered contracts to 14 projects: 12 solar and 2 wind. {_src("e1_news")} One selected proponent didn't sign its contract, leaving 13 projects and a shortfall of about 628 GWh a year, which carries into Window 2. {_src("w2_pres")} The weighted average price was $88.84/MWh: $86.71 for solar and $94.95 for wind. {_src("e1_table")}</p>
{_results_table(ENERGY_W1, slugs, root, "$/MWh")}

<h2>Capacity stream (LT2(c-1)): battery storage</h2>
<p>Three battery storage projects won 20-year contracts for {c_mw:,.0f} MW, above the 600 MW target, at a weighted average of $563.48/MW-business day. Proposals also included natural gas, bioenergy and combined heat and power; the stream was about 12 times oversubscribed. {_src("c1_table", "w2_pres")}</p>
{_results_table(CAPACITY_W1, slugs, root, "$/MW-day")}

<h2>What the results mean for Window 2</h2>
<ul>
<li><strong>Council support was the first filter.</strong> Every project in these tables that sits in a municipality had that council's support at submission. Councils that said no, like <a href="{root}councils/{slugs.get('Municipality of Shuniah', 'municipality-of-shuniah')}/">Shuniah</a> on a 400 MW storage project, kept those projects out of the competition. {_src("shuniah")}</li>
<li><strong>Southern projects were small.</strong> The southern winners were all agrivoltaic or small solar projects under 20 MW. {_src("e1_table")} See <a href="{root}guides/agrivoltaics-ontario/">agrivoltaics in Ontario</a>.</li>
<li><strong>The Window 2 target is larger.</strong> It covers the Window 1 shortfall, and repowered projects can compete. See the <a href="{root}guides/lt2-window-2/">LT2 Window 2 guide</a>.</li>
</ul>
{_faq_html(faq)}
{_cta(root)}
{_sources("e1_table", "e1_news", "c1_table", "w2_pres", "shuniah")}"""
    return _page("lt2-window-1-results", "IESO LT2 Window 1 results by municipality (energy & capacity)",
                 "Every IESO LT2 Window 1 contract (energy and capacity streams) with its municipality, MW, zone and price, from the IESO's final result tables.",
                 "IESO LT2 Window 1 results by municipality",
                 "Every project that won an LT2 Window 1 contract, the municipality it's in, its size and its price, from the IESO's final tables.",
                 body, today, crumb="LT2 Window 1 results", faq=faq)


def municipal_support(today: date, slugs: dict, timeline) -> str:
    root = "../../"

    def m(name):
        return _muni(name, name, slugs, root)
    faq = [("What is a municipal support resolution?",
            "A council resolution confirming that a municipality supports an energy project's proposal to the IESO. Under LT2, a project within a municipality's boundaries can't be submitted without one."),
           ("What is the difference between an MRSPS and a blanket resolution?",
            "A Municipal Resolution in Support of Proposal Submission (MRSPS) supports one specific project. A blanket resolution supports every project that meets criteria the council sets. Both count as a Municipal Support Confirmation."),
           ("Is there a template for a municipal support resolution?",
            "AMO's Municipal Energy Procurement Toolkit lists the mandatory elements of a resolution in an appendix, and the IESO publishes the prescribed Evidence of Municipal Support form for each procurement.")]
    body = f"""
<p>Under the IESO's Long-Term 2 (LT2) procurement, an energy project inside a municipality's boundaries needs that council's support before the developer can submit a proposal. If the municipality doesn't support it at submission, the project isn't eligible for a contract. {_src("ottawa_memo", "amo_faq")} That makes each council's process, timing and politics part of every project's critical path.</p>

<h2>The two kinds of support</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Type</th><th>What it covers</th><th>When councils use it</th></tr></thead><tbody>
<tr><td><strong>MRSPS</strong> (Municipal Resolution in Support of Proposal Submission)</td><td>One named project</td><td>Council wants to weigh each project, its site and its community engagement</td></tr>
<tr><td><strong>Blanket resolution</strong></td><td>Every project that meets the council's criteria</td><td>Council wants a faster, predictable path, often with authority delegated to staff</td></tr>
</tbody></table></div>
<p>Both are forms of Municipal Support Confirmation (MSC). {_src("pembina")} The developer submits the council's decision to the IESO on a prescribed Evidence of Municipal Support form. {_src("ieso_form")}</p>

<h2>How the process usually runs</h2>
<ol>
<li><strong>Pre-engagement.</strong> The developer contacts the municipality before submitting. In Window 1, pre-engagement had to be confirmed at least 60 days before proposals were due. {_src("ottawa_engage")}</li>
<li><strong>Community engagement.</strong> The developer holds the public meetings the IESO and the council require. {_src("pembina")}</li>
<li><strong>Staff report and council vote.</strong> Staff review the request against the council's protocol and recommend support, refusal or deferral. {_src("pembina")}</li>
<li><strong>Submission.</strong> The resolution goes into the proposal. Projects that later win still need permits, approvals and often zoning. {_src("amo_faq")}</li>
</ol>

<h2>How Ontario councils are handling it</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Approach</th><th>Source</th></tr></thead><tbody>
<tr><td>{m("Haldimand County")}</td><td>Kept blanket support and let the CAO issue support letters to projects that meet its criteria. Wind isn't eligible, and a community benefit agreement of $1,133/MW a year applies.</td><td>{_src("haldimand")}</td></tr>
<tr><td>{m("City of Richmond Hill")}</td><td>Staff proposed a blanket resolution with delegated authority for solar, and individual council votes for other technologies.</td><td>{_src("richmondhill")}</td></tr>
<tr><td>{m("Township of Selwyn")}</td><td>Adopted a written protocol setting out what proponents must provide with a support request.</td><td>{_src("selwyn")}</td></tr>
<tr><td>{m("Township of Puslinch")}</td><td>Acknowledged a 7 MW solar project without supporting it, and asked staff for an IESO protocol in Q1 2027.</td><td>{_src("puslinch")}</td></tr>
<tr><td>{m("City of Ottawa")}</td><td>Runs a stepped LT2 process and granted a Municipal Support Confirmation to a battery project on December 10, 2025.</td><td>{_src("ottawa_engage")}</td></tr>
<tr><td>{m("Municipality of Shuniah")}</td><td>Voted against support for a 400 MW, 3.2 GWh storage project before the capacity deadline.</td><td>{_src("shuniah")}</td></tr>
</tbody></table></div>
<p>More decisions as they're confirmed: the <a href="{root}tracker.html">municipal support tracker</a>.</p>

<h2>Templates and guidance</h2>
<ul>
<li><a href="{_e(S["amo_toolkit"][1])}" rel="nofollow">AMO's Municipal Energy Procurement Toolkit</a> lists the mandatory elements of a resolution and options for blanket resolutions.</li>
<li><a href="{_e(S["amo_dev"][1])}" rel="nofollow">AMO's guide for energy developers</a> covers what councils, staff and residents expect.</li>
<li><a href="{_e(S["pembina"][1])}" rel="nofollow">Pembina Institute's Power Playbook</a> explains the Municipal Support Confirmation step by step.</li>
</ul>
{_faq_html(faq)}
{_cta(root)}
{_sources("ottawa_memo", "amo_faq", "pembina", "ieso_form", "ottawa_engage", "amo_toolkit", "amo_dev", "haldimand", "richmondhill", "selwyn", "puslinch", "shuniah")}"""
    return _page("municipal-support-resolution", "Municipal support resolutions (MSC) for IESO projects in Ontario",
                 "What a municipal support resolution (MSC) is, MRSPS versus blanket resolutions, how the process runs, and how Ontario councils like Haldimand, Richmond Hill and Selwyn handle it.",
                 "Municipal support resolutions for IESO energy projects",
                 "What a municipal support resolution is, the two kinds, how councils decide, and how Ontario councils are handling requests for LT2.",
                 body, today, crumb="Municipal support resolutions", faq=faq)


def solar_battery(today: date, slugs: dict, timeline) -> str:
    root = "../../"

    def m(name):
        return _muni(name, name, slugs, root)
    solar = [r for r in ENERGY_W1 if r[4] == "Solar"]
    s_rows = "".join(f"<tr><td>{_muni(r[0], r[1], slugs, root)}</td><td>{_e(r[2])}</td><td class='n'>{r[5]:,.2f}</td></tr>" for r in solar)
    b_rows = "".join(f"<tr><td>{_muni(r[0], r[1], slugs, root)}</td><td>{_e(r[2])}</td><td class='n'>{r[5]:,.0f}</td></tr>" for r in CAPACITY_W1)
    faq = [("How many solar farms won IESO contracts in LT2?",
            f"{len(solar)} solar projects totalling {sum(r[5] for r in solar):,.1f} MW signed LT2 Window 1 contracts, most of them in Northern Ontario."),
           ("Can solar farms be built on farmland in Ontario?",
            "Not on prime agricultural land: the province bars ground-mounted solar in prime agricultural areas for these procurements. Agrivoltaic projects on other land did win LT2 contracts."),
           ("Where are Ontario's new battery storage projects?",
            "LT2 Window 1 contracted battery projects in Greater Napanee, Norfolk County and the District of Kenora. Earlier procurements (E-LT1 in 2023 and LT1 in 2024) contracted more storage across the province.")]
    body = f"""
<p>Ontario is adding solar and battery storage through the IESO's competitive procurements, and every project inside a municipality needs that council's support to bid. This page lists the projects with IESO contracts from LT2 Window 1 and the council decisions we've confirmed on others. {_src("e1_table", "c1_table")}</p>

<h2>Solar farms with LT2 contracts</h2>
<p>{len(solar)} solar projects, {sum(r[5] for r in solar):,.1f} MW in total, signed 20-year contracts in April–May 2026. The four southern projects are agrivoltaic or small solar, each under 20 MW. {_src("e1_table")} More: <a href="{root}guides/agrivoltaics-ontario/">agrivoltaics in Ontario</a>.</p>
<div class="scroll"><table class="tbl"><thead><tr><th>Municipality or location</th><th>Project</th><th class="n">MW</th></tr></thead><tbody>{s_rows}</tbody></table></div>
<p>Ground-mounted solar isn't allowed in prime agricultural areas under these procurements. {_src("ottawa_memo")} Prices and proponents: <a href="{root}guides/lt2-window-1-results/">LT2 Window 1 results</a>.</p>

<h2>Battery storage projects with LT2 contracts</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Municipality or location</th><th>Project</th><th class="n">MW</th></tr></thead><tbody>{b_rows}</tbody></table></div>
<p>These follow two earlier storage procurements: E-LT1 in 2023 (881.7 MW of storage) and LT1 in 2024 (10 battery facilities, 1,784 MW). {_src("elt1", "canrea_lt1")}</p>

<h2>Proposals and council decisions</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Project</th><th>Decision</th><th>Source</th></tr></thead><tbody>
<tr><td>{m("City of Ottawa")}</td><td>West Capital Power battery project (Capital Power)</td><td>Support granted, December 10, 2025</td><td>{_src("ottawa_engage")}</td></tr>
<tr><td>{m("Municipality of Shuniah")}</td><td>400 MW / 3.2 GWh storage (PowerBank)</td><td>Support refused, December 2025</td><td>{_src("shuniah")}</td></tr>
<tr><td>{m("Township of Centre Wellington")}</td><td>Elora BESS (Aypa Power)</td><td>Support letter issued, December 2023</td><td>{_src("elora")}</td></tr>
<tr><td>{m("Township of Puslinch")}</td><td>7 MW solar</td><td>Acknowledged, not supported yet; protocol due Q1 2027</td><td>{_src("puslinch")}</td></tr>
<tr><td>{m("Town of Minto")}</td><td>24 MW solar and 70 MW wind (Prowind)</td><td>Presented; no position yet</td><td>{_src("minto")}</td></tr>
</tbody></table></div>
<p>New requests reach councils every week ahead of <a href="{root}guides/lt2-window-2/">LT2 Window 2</a>. Public decisions appear on the <a href="{root}tracker.html">tracker</a> 14 days after subscribers get them.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("e1_table", "c1_table", "ottawa_memo", "elt1", "canrea_lt1", "ottawa_engage", "shuniah", "elora", "puslinch", "minto")}"""
    return _page("solar-and-battery-projects-ontario", "Solar farms and battery storage projects in Ontario, by municipality",
                 "Ontario solar farms and battery storage projects with IESO LT2 contracts, by municipality, plus recent council support decisions on new proposals.",
                 "Solar farms and battery storage projects in Ontario",
                 "Which Ontario solar and battery storage projects hold IESO contracts, where they are, and how councils voted on recent proposals.",
                 body, today, crumb="Solar and battery projects", faq=faq)


def where_councils_stand(today: date, slugs: dict, timeline) -> str:
    root = "../../"

    def m(name):
        return _muni(name, name, slugs, root)
    faq = [("How many Ontario councils have rejected wind projects?",
            "The Atmospheric Fund reported in December 2025, citing Wind Concerns Ontario, that at least 159 councils had passed blanket resolutions rejecting all wind projects."),
           ("Which Ontario municipalities support solar projects?",
            "As of December 2025, Mississauga, Whitby, Pickering, Richmond Hill and Caledon had passed resolutions supporting new solar projects, and Toronto had adopted a blanket resolution supporting clean energy proposals."),
           ("Do Ontario councils support natural gas plants?",
            "More than 20 municipal support resolutions for new natural gas projects had passed under LT2 by December 2025, including in Leamington and St. Clair Township.")]
    body = f"""
<p>Each Ontario council decides which energy projects can bid in IESO procurements, and their positions differ sharply by technology. Wind faces the most blanket refusals; solar, storage and gas have more paths to support. {_src("taf")} Technology guides: <a href="{root}guides/wind-projects-ontario/">wind</a>, <a href="{root}guides/solar-and-battery-projects-ontario/">solar and batteries</a>, <a href="{root}guides/agrivoltaics-ontario/">agrivoltaics</a>, <a href="{root}guides/new-nuclear-ontario/">new nuclear</a>.</p>

<h2>By technology</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Technology</th><th>What councils have done</th><th>Source</th></tr></thead><tbody>
<tr><td><strong>Wind</strong></td><td>At least 159 councils passed blanket resolutions rejecting all wind projects. Of 20 recent wind proposals, 3 got municipal approval, and 2 of those were later withdrawn.</td><td>{_src("taf")}</td></tr>
<tr><td><strong>Solar</strong></td><td>Mississauga, Whitby, Pickering, Richmond Hill and Caledon passed resolutions supporting new solar; most are rooftop projects of about 1 MW. Toronto adopted blanket support for clean energy proposals.</td><td>{_src("taf")}</td></tr>
<tr><td><strong>Natural gas</strong></td><td>More than 20 support resolutions for new gas projects under LT2, including in Leamington and St. Clair Township.</td><td>{_src("taf")}</td></tr>
<tr><td><strong>Battery storage</strong></td><td>Mixed: Ottawa and Centre Wellington supported projects; Shuniah refused a 400 MW project.</td><td>{_src("ottawa_engage", "elora", "shuniah")}</td></tr>
</tbody></table></div>

<h2>Councils with rules or recent decisions</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Position</th><th>Source</th></tr></thead><tbody>
<tr><td>{m("Haldimand County")}</td><td>Blanket support with criteria; staff issue letters. Solar, storage, hydro, biomass, nuclear and gas are eligible; wind isn't.</td><td>{_src("haldimand")}</td></tr>
<tr><td>{m("City of Richmond Hill")}</td><td>Staff proposed delegated blanket support for solar; other technologies go to council.</td><td>{_src("richmondhill")}</td></tr>
<tr><td>{m("Township of Selwyn")}</td><td>Written protocol for support requests (By-law 2025-049).</td><td>{_src("selwyn")}</td></tr>
<tr><td>{m("Township of Puslinch")}</td><td>No support until its IESO protocol is written, expected Q1 2027.</td><td>{_src("puslinch")}</td></tr>
<tr><td>{m("Town of Minto")}</td><td>Prowind presented 70 MW of wind and 24 MW of solar; council hasn't taken a position.</td><td>{_src("minto")}</td></tr>
<tr><td>{m("Township of Wellesley")}</td><td>RES Canada presented an early 200 MW wind proposal; the mayor called opinion roughly split.</td><td>{_src("wellesley")}</td></tr>
<tr><td>{m("City of Ottawa")}</td><td>Stepped LT2 process; supported a battery project in December 2025.</td><td>{_src("ottawa_engage")}</td></tr>
<tr><td>{m("Municipality of Shuniah")}</td><td>Refused support for a 400 MW storage project in December 2025.</td><td>{_src("shuniah")}</td></tr>
</tbody></table></div>
<p>Councils change: the councils elected on October 26, 2026 took office on November 15 and will decide <a href="{root}guides/lt2-window-2/">LT2 Window 2</a> requests. Look up any council: <a href="{root}councils/">all {councils_read()} councils we read</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("taf", "haldimand", "richmondhill", "selwyn", "puslinch", "minto", "wellesley", "ottawa_engage", "elora", "shuniah")}"""
    return _page("where-ontario-councils-stand", "Where Ontario councils stand on solar, wind, batteries and gas",
                 "Which Ontario councils reject wind, support solar, back gas plants or have protocols for IESO energy projects, with sources for every decision.",
                 "Where Ontario councils stand on energy projects",
                 "Which councils reject wind, support solar, back gas or have written rules for IESO projects, with a source for each.",
                 body, today, crumb="Where councils stand", faq=faq)


def new_nuclear(today: date, slugs: dict, timeline) -> str:
    root = "../../"

    def m(name, label=None):
        slug = slugs.get(name)
        return f'<a href="{root}councils/{slug}/">{_e(label or name)}</a>' if slug else _e(label or name)
    faq = [("Where is the Wesleyville nuclear project?",
            "At Ontario Power Generation's Wesleyville site in the Municipality of Port Hope, on Lake Ontario. OPG is studying up to "
            "10,000 MWe of new nuclear there; the federal impact assessment is under way and no reactor technology has been chosen."),
           ("Is the Darlington SMR under construction?",
            "Yes. The Canadian Nuclear Safety Commission lists one BWRX-300 unit under construction at Darlington in Clarington. "
            "The licence to construct was granted in April 2025, and OPG has said the first unit should be in commercial service by 2030."),
           ("How big is the Bruce C project?",
            "Up to 4,800 MWe of new nuclear capacity at the existing Bruce Power site in the Municipality of Kincardine. It is going "
            "through an integrated federal impact assessment by a review panel.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>3</strong><span>new nuclear projects, three host councils</span></div>
<div class="stat"><strong>Up to 10,000 MWe</strong><span>proposed at Wesleyville, Port Hope</span></div>
<div class="stat"><strong>1 unit</strong><span>under construction at Darlington</span></div>
</div>
<p>Ontario is planning new nuclear generation alongside the wind, solar and storage it buys through the IESO. The IESO says the province's electricity demand could grow by as much as 90% by 2050. {_src("ieso_w1_overview")} Three new nuclear projects are moving, each at an existing nuclear site and each with a host council: {m("Municipality of Clarington", "Clarington")}, {m("Municipality of Port Hope", "Port Hope")} and {m("Municipality of Kincardine", "Kincardine")}.</p>

<h2>The three projects</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Project and host council</th><th>Proponent</th><th>Size</th><th>Where it stands</th></tr></thead><tbody>
<tr><td><strong>Darlington New Nuclear Project</strong><span class="m">{m("Municipality of Clarington")}</span></td><td>Ontario Power Generation</td><td>Up to 4 BWRX-300 small modular reactors, 300 MWe each</td><td>Licence to construct one unit granted April 2025 (valid to March 31, 2035). One unit under construction. OPG applied for a 20-year operating licence on March 25, 2026. {_src("cnsc_dnnp")}</td></tr>
<tr><td><strong>New Nuclear at Wesleyville</strong><span class="m">{m("Municipality of Port Hope")}</span></td><td>Ontario Power Generation</td><td>Up to 10,000 MWe; technology not yet selected</td><td>Federal impact assessment started with OPG's Initial Project Description (public notice January 12, 2026). {_src("iaac_wes_notice", "iaac_wes")}</td></tr>
<tr><td><strong>Bruce C Nuclear Project</strong><span class="m">{m("Municipality of Kincardine")}</span></td><td>Bruce Power</td><td>Up to 4,800 MWe; reactor-neutral assessment</td><td>Integrated impact assessment by a review panel, now in Phase 2 (impact statement). {_src("cnsc_bruce", "iaac_bruce")}</td></tr>
</tbody></table></div>

<h2>Darlington SMRs (Clarington)</h2>
<p>OPG chose the GE Vernova Hitachi BWRX-300 for the Darlington site in December 2021 and applied for a licence to construct in October 2022. The Commission authorized construction of one reactor in April 2025, and the first regulatory hold point (the reactor building foundation) was lifted on March 30, 2026. A future application could cover up to three more units. {_src("cnsc_dnnp")} The province approved construction of the first of four units on May 8, 2025. OPG expects that unit in service by the end of 2030, producing 300 MW, enough for about 300,000 homes; the full fleet of four would produce 1,200 MW. {_src("opg_smr", "opg_newnuclear")} The four units are budgeted at $20.9 billion. {_src("cbc_smr")}</p>

<h2>Wesleyville (Port Hope)</h2>
<p>OPG is studying up to 10,000 MWe at its Wesleyville site, assessed for a 78-year operating life with on-site storage of used fuel. The federal assessment uses a bounding approach because no technology has been chosen. {_src("iaac_wes")} OPG and the Municipality of Port Hope signed a memorandum of understanding on February 12, 2026, and OPG's own timeline puts regulatory approvals and agreements with Port Hope and First Nations in the late 2020s. {_src("opg_wes_letter")} OPG updated Port Hope council on April 21, 2026 and held public sessions in Port Hope and {m("Town of Cobourg", "Cobourg")} that May. {_src("opg_wes_council")} Some residents have pushed back, citing the town's history of radioactive waste cleanup; the mayor has said that cleanup and the Wesleyville project are separate. {_src("bnn_wes")}</p>

<h2>Bruce C (Kincardine)</h2>
<p>Bruce Power proposes up to 4,800 MWe of new capacity at its existing site in Kincardine. {_src("cnsc_bruce")} The Impact Assessment Agency decided on December 20, 2024 that a federal impact assessment is required, and the assessment is being run by a review panel. {_src("iaac_bruce_dec", "iaac_bruce")} Nearby councils we read include {m("Town of Saugeen Shores", "Saugeen Shores")}, {m("Township of Huron-Kinloss", "Huron-Kinloss")} and {m("Bruce County")}.</p>

<h2>What host councils decide</h2>
<p>Nuclear projects are licensed by the Canadian Nuclear Safety Commission, but host councils are involved through agreements with the proponent and the federal impact assessment, as Port Hope's memorandum with OPG shows. {_src("opg_wes_letter")} Council Radar reads the agendas and minutes of these councils every morning and reports new nuclear items alongside solar, wind, storage and gas. See <a href="{root}guides/where-ontario-councils-stand/">where Ontario councils stand on energy projects</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("cnsc_dnnp", "opg_smr", "opg_newnuclear", "cbc_smr", "iaac_wes", "iaac_wes_notice", "opg_wes_letter", "opg_wes_council", "bnn_wes", "cnsc_bruce", "iaac_bruce", "iaac_bruce_dec", "ieso_w1_overview")}"""
    return _page("new-nuclear-ontario", "New nuclear in Ontario: Wesleyville, Darlington SMR and Bruce C",
                 "Ontario's three new nuclear projects: Darlington SMRs in Clarington, Wesleyville in Port Hope and Bruce C in Kincardine. Size, status and host councils, with sources.",
                 "New nuclear projects in Ontario",
                 "Where the Darlington SMRs, Wesleyville and Bruce C stand, how big each is, and which councils host them.",
                 body, today, crumb="New nuclear", faq=faq)


def wind_projects(today: date, slugs: dict, timeline) -> str:
    root = "../../"

    def m(name, label=None):
        slug = slugs.get(name)
        return f'<a href="{root}councils/{slug}/">{_e(label or name)}</a>' if slug else _e(label or name)
    wind = [r for r in ENERGY_W1 if r[4] == "Wind"]
    w_rows = "".join(f"<tr><td>{_muni(r[0], r[1], slugs, root)}</td><td>{_e(r[2])}<br><span class='m'>{_e(r[3])}</span></td>"
                     f"<td class='n'>{r[5]:,.0f}</td><td class='n'>${r[7]:,.2f}</td></tr>" for r in wind)
    faq = [("How many wind farms won IESO LT2 contracts?",
            "The IESO selected two wind projects (400 MW) in LT2 Window 1. One signed its contract: Northern Breeze, 200 MW, "
            "in the Unorganized District of Thunder Bay."),
           ("Can existing Ontario wind farms bid for new contracts?",
            "Yes. LT2 Window 2 allows repowering of existing facilities over 1 MW that meet the IESO's eligibility paths, for new "
            "20-year contracts. Repowering proposals still need municipal support."),
           ("Do Ontario councils support wind turbines?",
            "Mostly not. The Atmospheric Fund reported in December 2025 that at least 159 councils had passed blanket resolutions "
            "rejecting all wind projects, and only 3 of 20 recent wind proposals got municipal approval.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>1</strong><span>new wind contract signed in LT2 Window 1</span></div>
<div class="stat"><strong>159+</strong><span>councils with blanket wind refusals</span></div>
<div class="stat"><strong>Repowering</strong><span>allowed in Window 2</span></div>
</div>
<p>New wind in Ontario comes through the IESO's procurements, and every wind project on municipal land needs that council's support before it can bid. That is the hardest step for wind: more councils have refused wind outright than any other technology. {_src("taf", "ottawa_memo")}</p>

<h2>Wind in LT2 Window 1</h2>
<p>The IESO selected 2 wind projects, 400 MW in total, alongside 12 solar projects. {_src("ieso_w1_overview")} Twelve solar contracts and one wind contract were signed. {_src("ieso_llt_jun")} The wind contract is in the north, on Crown land:</p>
<div class="scroll"><table class="tbl"><thead><tr><th>Location</th><th>Project and proponent</th><th class="n">MW</th><th class="n">$/MWh</th></tr></thead><tbody>{w_rows}</tbody></table></div>
<p>Source for prices and locations: the IESO's final result table. {_src("e1_table")} Every project: <a href="{root}guides/lt2-window-1-results/">LT2 Window 1 results by municipality</a>.</p>

<h2>Other recent wind contracts</h2>
<p>The IESO's medium-term procurements have also contracted wind: MT1 included 1 wind facility, and MT2(e) contracted 995 MW, including 16 wind facilities, on 5-year contracts starting between 2026 and 2029. {_src("ieso_apr21")}</p>

<h2>Window 2: repowering existing wind farms</h2>
<p>For the first time, LT2 Window 2 lets existing facilities over 1 MW rebuild or upgrade and compete for a new 20-year contract, if they meet one of the IESO's eligibility paths. The mandatory municipal support requirement applies to repowering too. {_src("w2_pres")} Dates and rules: <a href="{root}guides/lt2-window-2/">LT2 Window 2 guide</a>.</p>

<h2>Where councils stand on wind</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Position or proposal</th><th>Source</th></tr></thead><tbody>
<tr><td>Across Ontario</td><td>At least 159 councils have blanket resolutions rejecting all wind projects. Of 20 recent wind proposals, 3 got municipal approval, and 2 of those were later withdrawn.</td><td>{_src("taf")}</td></tr>
<tr><td>{m("Haldimand County")}</td><td>Blanket support for energy projects that meet its criteria, but wind isn't eligible.</td><td>{_src("haldimand")}</td></tr>
<tr><td>{m("Town of Minto")}</td><td>Prowind presented 70 MW of wind and 24 MW of solar; residents raised concerns and council hasn't taken a position.</td><td>{_src("minto")}</td></tr>
<tr><td>{m("Township of Wellesley")}</td><td>RES Canada presented an early-stage 200 MW wind proposal; the mayor described opinion as roughly split.</td><td>{_src("wellesley")}</td></tr>
</tbody></table></div>
<p>New councils elected on October 26, 2026 will hear Window 2 requests, and some may revisit earlier refusals. More: <a href="{root}guides/where-ontario-councils-stand/">where Ontario councils stand</a> and <a href="{root}guides/council-decisions/">council decisions by month</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("ieso_w1_overview", "ieso_llt_jun", "e1_table", "ieso_apr21", "w2_pres", "taf", "ottawa_memo", "haldimand", "minto", "wellesley")}"""
    return _page("wind-projects-ontario", "Wind farms in Ontario: IESO contracts and council positions",
                 "Ontario wind farms with IESO contracts, repowering in LT2 Window 2, and where councils stand on wind turbines, from IESO tables and council records.",
                 "Wind farms and wind turbines in Ontario",
                 "Which new wind projects hold IESO contracts, how repowering works in Window 2, and why council support is the hardest step for wind.",
                 body, today, crumb="Wind projects", faq=faq)


def agrivoltaics(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    agv = [r for r in ENERGY_W1 if "Agrivoltaics" in r[2]]
    a_rows = "".join(f"<tr><td>{_muni(r[0], r[1], slugs, root)}</td><td>{_e(r[2])}<br><span class='m'>{_e(r[3])}</span></td>"
                     f"<td class='n'>{r[5]:,.2f}</td><td class='n'>${r[7]:,.2f}</td></tr>" for r in agv)
    total = sum(r[5] for r in agv)
    faq = [("What is agrivoltaics?",
            "A dual land use where solar panels and farming share the same land, designed so the land stays in agricultural production."),
           ("Did agrivoltaic projects win IESO contracts in Ontario?",
            f"Yes. {len(agv)} projects named as agrivoltaics signed LT2 Window 1 contracts, {total:,.1f} MW in total, in "
            + ", ".join(r[0] for r in agv) + "."),
           ("Can solar be built on prime farmland under LT2?",
            "No new ground-mounted solar is permitted in prime agricultural areas, and no new electricity projects in specialty crop areas. "
            "Other projects in prime agricultural areas need an Agricultural Impact Assessment completed to the local municipality's satisfaction.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{len(agv)}</strong><span>agrivoltaic projects with LT2 contracts</span></div>
<div class="stat"><strong>{total:,.1f} MW</strong><span>combined capacity</span></div>
<div class="stat"><strong>Council</strong><span>decides on Agricultural Impact Assessments</span></div>
</div>
<p>Agrivoltaics combines solar panels and farming on the same land, designed to keep it in agricultural production. {_src("agv_canada")} In Ontario's LT2 procurement, the southern solar projects that won were small, and three of them are agrivoltaic. {_src("e1_table")}</p>

<h2>Agrivoltaic projects with LT2 contracts</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Municipality</th><th>Project and proponent</th><th class="n">MW</th><th class="n">$/MWh</th></tr></thead><tbody>{a_rows}</tbody></table></div>
<p>All signed 20-year contracts in the LT2 energy stream. {_src("e1_table")} Every project: <a href="{root}guides/lt2-window-1-results/">LT2 Window 1 results by municipality</a>.</p>

<h2>The farmland rules in LT2</h2>
<ul>
<li><strong>Specialty crop areas are off limits</strong> to new electricity projects, and <strong>new ground-mounted solar isn't permitted in prime agricultural areas.</strong> {_src("omafa_23")}</li>
<li><strong>The council decides on the Agricultural Impact Assessment.</strong> Projects proposed in prime agricultural areas need an AIA completed to the satisfaction of the local municipality; the agriculture ministry advises but doesn't approve. {_src("ieso_aia_qa")}</li>
<li><strong>Two stages.</strong> The first (avoid) is done before the bid; the second and third (minimize and mitigate) must be met within 18 months of the contract award. {_src("amo_lt2req")}</li>
</ul>
<p>Agrivoltaics Canada argued in December 2024 that the IESO's framework treats agrivoltaics the same as ground-mounted solar, without recognizing its farming benefits, and asked the province to change that. {_src("agv_canada")} The IESO is also reviewing how the AIA applies to repowered sites in Window 2. {_src("w2_pres")}</p>

<h2>Why it matters for Window 2</h2>
<p>For solar on farmland in southern Ontario, the site's designation and the council's view of the AIA decide whether a project can bid. Councils set their own protocols for support requests, and new councils took office on November 15, 2026. See <a href="{root}guides/municipal-support-resolution/">how municipal support resolutions work</a> and <a href="{root}guides/solar-and-battery-projects-ontario/">solar and battery projects in Ontario</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("agv_canada", "e1_table", "omafa_23", "ieso_aia_qa", "amo_lt2req", "w2_pres")}"""
    return _page("agrivoltaics-ontario", "Agrivoltaics in Ontario: LT2 projects and farmland rules",
                 "Ontario agrivoltaic solar projects with IESO LT2 contracts, plus the prime agricultural area and Agricultural Impact Assessment rules councils apply.",
                 "Agrivoltaics in Ontario",
                 "The agrivoltaic projects that won LT2 contracts, the farmland rules that apply, and the council's role in the Agricultural Impact Assessment.",
                 body, today, crumb="Agrivoltaics", faq=faq)


def integrated_energy_plan(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    faq = [("What is Ontario's Integrated Energy Plan?",
            "Energy for Generations is Ontario's first integrated energy plan, released on June 12, 2025. It covers electricity, natural gas, "
            "hydrogen, storage and other energy sources together, with a planning horizon to 2050, and is to be renewed on a five-year cycle."),
           ("Who is Ontario's energy minister?",
            "Stephen Lecce is Ontario's Minister of Energy and Mines. He released the Integrated Energy Plan in June 2025 and presented the "
            "ministry's 2026–27 estimates to the legislature's Standing Committee on the Interior on September 29, 2026."),
           ("How much will Ontario's electricity demand grow?",
            "Law firm summaries of the plan put growth at about 75% over the next 25 years. The IESO says demand could grow by as much as 90% by 2050."),
           ("What does the Integrated Energy Plan mean for municipalities?",
            "The province buys most new supply through IESO procurements like LT2, and in those, municipalities decide whether they are "
            "willing hosts. A project on municipal land needs a council support resolution before it can bid.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>June 12, 2025</strong><span>Ontario's first integrated energy plan released</span></div>
<div class="stat"><strong>2050</strong><span>planning horizon</span></div>
<div class="stat"><strong>5 years</strong><span>planning cycle from 2025</span></div>
</div>
<p><em>Energy for Generations: Ontario's Integrated Plan to Power the Strongest Economy in the G7</em> is Ontario's first integrated energy plan. It sets a planning horizon to 2050 and brings electricity, natural gas, hydrogen, storage and other energy sources into one plan. {_src("iep_page")} It was approved by Order in Council on June 11, 2025 under the Electricity Act, 1998, which lets the minister issue such a plan with cabinet approval. {_src("iep_oic")} Minister of Energy and Mines Stephen Lecce launched it on June 12, 2025. {_src("blakes_iep")}</p>

<h2>What the plan says</h2>
<ul>
<li><strong>Demand is rising fast.</strong> Summaries of the plan put electricity demand growth at about 75% over the next 25 years. {_src("blakes_iep")} The IESO's own outlook says up to 90% by 2050. {_src("ieso_w1_overview")}</li>
<li><strong>Nuclear and hydro stay the backbone.</strong> Together they supply nearly 75% of Ontario's electricity today. {_src("torys_iep")} The plan backs new nuclear at Bruce Power and Port Hope and four SMRs at Darlington totalling 1,200 MW. {_src("iep_page", "mccarthy_iep")} See <a href="{root}guides/new-nuclear-ontario/">new nuclear projects in Ontario</a>.</li>
<li><strong>Natural gas keeps a role.</strong> The plan includes Ontario's first Natural Gas Policy Statement, which treats gas as a key part of the energy mix for growth, reliability and affordability. {_src("torys_iep", "ngps_ero")}</li>
<li><strong>Planning repeats every five years.</strong> Starting in 2025, Ontario runs a five-year cycle of integrated planning across all fuels. {_src("mccarthy_iep")}</li>
<li><strong>The IESO and OEB carry it out.</strong> Ministerial directives tell the IESO and the Ontario Energy Board to implement the plan, including in the IESO's Annual Planning Outlook and regional plans. {_src("iep_ieso_dir", "mccarthy_iep")}</li>
</ul>

<h2>Who decides: the minister, the IESO and councils</h2>
<p>Stephen Lecce is Minister of Energy and Mines; he presented the ministry's 2026–27 estimates to the legislature's Standing Committee on the Interior on September 29, 2026. {_src("ola_estimates")} On September 10, 2026, Matthew Rae was designated Associate Minister of Energy-Intensive Industries in the same ministry. {_src("oic_rae")} The minister directs the IESO, which plans the grid and runs procurements like LT2. {_src("ieso_corp")} In those procurements, municipalities determine whether they are willing hosts for new supply. {_src("ieso_municipal")} The province is also reviewing its Municipal Energy Plan grant program to support community energy planning. {_src("mep_ero")}</p>

<h2>What it means for the next council term</h2>
<p>The plan's new supply still has to be sited somewhere, and for solar, wind, storage and gas on municipal land, that means a council vote. Councils elected on October 26, 2026 will hear the support requests for <a href="{root}guides/lt2-window-2/">LT2 Window 2</a>, with proposals expected in 2027. See <a href="{root}guides/municipal-support-resolution/">how municipal support resolutions work</a> and <a href="{root}guides/where-ontario-councils-stand/">where Ontario councils stand</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("iep_page", "iep_oic", "blakes_iep", "torys_iep", "mccarthy_iep", "ngps_ero", "iep_ieso_dir", "iep_ieso_news", "ieso_w1_overview", "ola_estimates", "oic_rae", "ieso_corp", "ieso_municipal", "mep_ero")}"""
    return _page("ontario-integrated-energy-plan", "Ontario Integrated Energy Plan (Energy for Generations) explained",
                 "What Ontario's Integrated Energy Plan says about demand, nuclear, gas and procurement, who the energy minister is, and what it means for councils.",
                 "Ontario's Integrated Energy Plan, explained",
                 "What <em>Energy for Generations</em> commits to, who carries it out, and why council votes still decide where new supply goes.",
                 body, today, crumb="Integrated Energy Plan", faq=faq)


def long_lead_time(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    faq = [("When are Long Lead-Time RFP proposals due?",
            "The IESO lists the proposal submission deadline as November 26, 2026 at 3:00 p.m. EPT, for both the energy stream (LLT(e)) and "
            "the capacity stream (LLT(c)). Registration closed on October 6, 2026, and only registered proponents can submit. The IESO notes that dates are subject to change."),
           ("What does the LLT RFP buy?",
            "Hydroelectric generation of 1 MW or more in the energy stream, up to 1 TWh a year, and long-duration storage of 10 MW or more in the "
            "capacity stream (compressed air, pumped hydro, liquid air and pumped thermal storage), up to 800 MW. Projects are expected online by 2035 and get 40-year contracts."),
           ("Does an LLT project need council support?",
            "Yes, if it is on land within a municipality. The IESO's municipal guide says the proposal must include a Municipal Support Confirmation, "
            "either a project-specific support resolution or a blanket resolution plus a confirmation letter. Without it the IESO cannot consider the project. "
            "Projects in unincorporated territory do not need one."),
           ("When will the IESO pick LLT projects?",
            "The IESO's target date to notify selected proponents is May 25, 2027.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>Nov 26, 2026</strong><span>proposals due, 3:00 p.m. EPT</span></div>
<div class="stat"><strong>40 years</strong><span>contract term</span></div>
<div class="stat"><strong>800 MW + 1 TWh</strong><span>capacity and energy targets</span></div>
<div class="stat"><strong>May 25, 2027</strong><span>target to notify selected projects</span></div>
</div>
<p>The Long Lead-Time (LLT) RFP is the IESO's procurement for resources that take years to build. Eligible resources are hydroelectric and certain long-duration energy storage technologies, and successful projects are offered a 40-year contract. {_src("ieso_llt_page")} The energy stream aims for up to 1 TWh of annual generation from waterpower of 1 MW or more. The capacity stream aims for up to 800 MW of compressed air, pumped hydro, liquid air and pumped thermal storage of 10 MW or more. Projects are expected online by 2035. {_src("ieso_llt_guide")}</p>

<h2>The schedule</h2>
<ul>
<li><strong>Registration</strong> closed on October 6, 2026. Only registered proponents can submit. {_src("ieso_llt_page")}</li>
<li><strong>Proposals</strong> are due November 26, 2026 at 3:00 p.m. EPT, for both streams. {_src("ieso_llt_page")} Dentons noted in May that the October 2026 municipal elections created "a compressed window for obtaining council resolutions". {_src("dentons_llt")}</li>
<li><strong>Selection.</strong> The IESO's target date to notify selected proponents is May 25, 2027. The IESO says the dates are subject to change. {_src("ieso_llt_page")}</li>
</ul>

<h2>Council support is required at submission</h2>
<p>For a project on land within a municipality, the developer must include a Municipal Support Confirmation with the proposal. It can be a Municipal Resolution in Support of Proposal Submission, or a blanket support resolution with a project-specific confirmation letter. Without it, the IESO cannot consider the project. The developer must also give the municipality a pre-engagement notice at least 60 days before the support confirmation. Projects in unincorporated territory don't need one. {_src("ieso_llt_guide")} Councils use the IESO's prescribed form. {_src("ieso_form")} In prime agricultural areas, the first component of the Agricultural Impact Assessment must be met by the proposal deadline. {_src("ieso_llt_guide")} See <a href="{root}guides/municipal-support-resolution/">how municipal support resolutions work</a>.</p>

<h2>A council that said no</h2>
<p>On August 13, 2026, Bluewater council in Huron County voted 9-0 against Bedrock Energy and Capstone Infrastructure's 382 MW / 3,056 MWh compressed air energy storage project, which was aimed at the LLT RFP. A councillor told pv magazine that agricultural land use was behind the decision. {_src("essnews_bluewater")} Without a support resolution, a project inside a municipality can't be considered. {_src("ieso_llt_guide")}</p>

<h2>After the deadline</h2>
<p>Once proposals are in, the next council decisions on new supply come through <a href="{root}guides/lt2-window-2/">LT2 Window 2</a>, which also needs council support at submission. The councils elected on October 26, 2026 will hear those requests. See <a href="{root}guides/where-ontario-councils-stand/">where Ontario councils stand</a>.</p>
{_faq_html(faq)}
{_cta(root)}
{_sources("ieso_llt_page", "ieso_llt_guide", "ieso_form", "dentons_llt", "essnews_bluewater")}"""
    return _page("long-lead-time-rfp", "IESO Long Lead-Time RFP: deadline, rules and council support",
                 "When LLT proposals are due, what the IESO is buying, why a council support confirmation is required, and what happens next.",
                 "IESO Long Lead-Time (LLT) RFP",
                 "Hydro and long-duration storage on 40-year contracts. Proposals are due November 26, 2026, and projects inside a municipality need council support.",
                 body, today, crumb="Long Lead-Time RFP", faq=faq)


# --- Housing edition guides ------------------------------------------------------------------------------
# Facts below come only from council agenda packages Council Radar read (data/excerpts/, feed=housing).
_ESC = "https://pub-{}.escribemeetings.com/Meeting.aspx?Id={}&Agenda={}&lang={}"
S.update({
    "olt_ottawa": ("City of Ottawa, City Council agenda, November 12, 2026 (item 15.5, report ACS2026-PDB-PS-0072)",
                   _ESC.format("ottawa", "7e8e2766-5703-4860-9fc6-7b51b4bd783a", "Agenda", "French")),
    "olt_mississauga": ("City of Mississauga, Council agenda, November 25, 2026 (closed session item 21.1)",
                        _ESC.format("mississauga", "b8d22c9c-7009-4716-ba20-fe9fb33fa902", "Agenda", "English")),
    "olt_kincardine": ("Municipality of Kincardine, Council agenda, November 25, 2026 (report Development Services-2026-15)",
                       _ESC.format("kincardine", "d50a5541-32d3-4322-bedf-399edb5d04cd", "Agenda", "English")),
    "olt_king": ("Township of King, Council agenda, November 2, 2026 (closed session item 3.1)",
                 _ESC.format("king", "a834bacf-11ab-4439-ab2c-4cd81674e3fe", "Agenda", "English")),
    "olt_eastgarafraxa": ("Township of East Garafraxa, Special Council agenda, November 17, 2026 (item 7.2)",
                          _ESC.format("eastgarafraxa", "a2ac97e2-2662-4de1-af02-e05e2c20b83a", "Agenda", "English")),
    "olt_wasaga": ("Town of Wasaga Beach, Council agenda, November 26, 2026 (closed session item 17.3.1)",
                   _ESC.format("wasagabeach", "bfdd1911-670c-4df3-9029-623d45ee0dc0", "Agenda", "English")),
    "olt_markham": ("City of Markham, Council agenda, November 10, 2026 (confidential items 13.2.1 and 13.2.2)",
                    _ESC.format("markham", "a1c9d196-93f3-4e0b-9557-74b55051c0ec", "Merged", "English")),
    "olt_bradford": ("Town of Bradford West Gwillimbury, Committee of Adjustment agenda, November 25, 2026",
                     _ESC.format("bradfordwestgwillimbury", "0266e026-8fab-49b9-ae9e-515173ee0de5", "Agenda", "English")),
    "olt_kitchener": ("City of Kitchener, Planning and Strategic Initiatives Committee agenda, November 30, 2026",
                      _ESC.format("kitchener", "dd38ce04-e03e-472e-88b6-2c92e6b10aa8", "Agenda", "English")),
    "olt_site": ("Ontario Land Tribunal website (linked from Kitchener's planning notices)", "https://olt.gov.on.ca/"),
    "olt_haldimand": ("Haldimand County, Information Package, November 9, 2026",
                      _ESC.format("haldimandcounty", "268e86db-f7ae-4401-b1e6-1253ef70bd38", "Agenda", "English")),
    "olt_georgianbluffs": ("Township of Georgian Bluffs, Council agenda, November 4, 2026 (item 9.2.15)",
                           _ESC.format("georgianbluffs", "2b800aa7-f759-41a1-9182-71460b86cdec", "Agenda", "English")),
    "olt_northgrenville": ("Municipality of North Grenville, Council agenda, November 3, 2026 (item N.3)",
                           _ESC.format("northgrenville", "2308f660-dc3c-411d-a6f4-7eb640280387", "Agenda", "English")),
    "olt_eg_info": ("Township of East Garafraxa, Information Items Package, November 17, 2026 (item 2.13)",
                    _ESC.format("eastgarafraxa", "632a6e76-49b4-4b2b-877e-c9afd938fdd4", "Agenda", "English")),
    "olt_northperth": ("Municipality of North Perth, Regular Council agenda, November 9, 2026",
                       _ESC.format("northperth", "5c2919fb-4f2c-4e3a-9314-7cfa9d75f463", "Agenda", "English")),
})


S.update({
    "olt_hamilton_dec1": ("City of Hamilton, Council agenda, December 1, 2026 (closed item 13.3, LS26016)",
        _ESC.format("hamilton", "d0563948-8464-4568-a567-a13cd772f4e4", "Merged", "English")),
    "olt_southgate_dec2": ("Township of Southgate, Council agenda, December 2, 2026 (item 9.2.2, CAO2026-027)",
        _ESC.format("southgate", "1704cdf4-c6f7-43c0-8efa-9395132e4aa4", "Merged", "English")),
    "olt_king_dec7": ("Township of King, Council agenda, December 7, 2026 (closed item 3.1)",
        _ESC.format("king", "54c1c3ca-8c44-4db7-96e8-91739220f27f", "Agenda", "English")),
    "olt_brampton": ("City of Brampton, Council agenda, December 9, 2026 (closed item 19.3)",
        _ESC.format("brampton", "83379f06-75c3-4948-abf0-09d5a1e5e6c7", "Agenda", "English")),
    "olt_georgina": ("Town of Georgina, Council agenda, December 9, 2026 (closed items 17.1a and 17.1b)",
        _ESC.format("georgina", "c5faf36f-c926-4a3b-9d80-95f167a822a0", "Agenda", "English")),
    "olt_hamilton_dec11": ("City of Hamilton, Special Council agenda, December 11, 2026 (confidential report LS26018(a))",
        _ESC.format("hamilton", "984b6376-5e05-480d-9749-52d104e29917", "Agenda", "English")),
    "olt_clearview": ("Township of Clearview, Council agenda, December 14, 2026 (by-law 26-82)",
        _ESC.format("clearview", "b27894ec-ce26-465a-8fc7-ed92cacd5aa5", "Agenda", "English")),
    "olt_pickering": ("City of Pickering, Special Council agenda, December 14, 2026 (confidential item 3.2)",
        _ESC.format("pickering", "a98a1bf7-6034-4899-8403-6c6d29e353c3", "Agenda", "English")),
    "olt_haldimand_dec14": ("Haldimand County, Council in Committee agenda, December 14, 2026 (closed item 3)",
        _ESC.format("haldimandcounty", "bd732c4d-a1e4-48cc-a11b-1b72bf7f2a1c", "Agenda", "English")),
    "olt_cobourg": ("Town of Cobourg, Council agenda, December 16, 2026 (motion 8.3)",
        _ESC.format("cobourg", "87f1edcd-8ab6-4f82-8815-80ace3a8b942", "Agenda", "English")),
    "olt_southgate_dec16": ("Township of Southgate, Council agenda, December 16, 2026 (correspondence 11.8)",
        _ESC.format("southgate", "44c3920c-46c5-4d9e-a9fd-a96178e167cc", "Agenda", "English")),
    "olt_bradford_dec15": ("Town of Bradford West Gwillimbury, Council agenda, December 15, 2026 (correspondence 11.1)",
        _ESC.format("bradfordwestgwillimbury", "c7455a1c-71a2-4ceb-aab5-4469d416795e", "Agenda", "English")),
    "olt_grandvalley": ("Town of Grand Valley, Information Items, December 8, 2026 (item 1.1)",
        _ESC.format("townofgrandvalley", "c5cf1deb-0a37-4798-aef3-fb860b128fa7", "Agenda", "English")),
})

# (council, what the agenda shows, meeting date, source key). Exact wording from the agenda packages.
OLT_MATTERS = [
    ("City of Ottawa", "Ontario Land Tribunal settlement on an official plan amendment and zoning by-law amendment for "
     "2175 Prince of Wales Drive (Knoxdale-Merivale, Ward 9), report ACS2026-PDB-PS-0072, after Planning and Housing Committee on November 4",
     "2026-11-12", "olt_ottawa"),
    ("City of Mississauga", "Closed session: instructions on a revised proposed settlement of the appeals to the Ontario Land "
     "Tribunal by NYX Tannery LP for 51 and 57 Tannery Street and 208 Emby Drive (Ward 11)", "2026-11-25", "olt_mississauga"),
    ("Municipality of Kincardine", "Staff report on OLT-26-000700 (Bruce Road 23, Soaring Eagles), with "
     "by-laws Z-2025-020 and L-2025-008 attached", "2026-11-25", "olt_kincardine"),
    ("Town of Wasaga Beach", "Closed session: OLT-24-001047 (10 Club Court)", "2026-11-26", "olt_wasaga"),
    ("Township of East Garafraxa", "Tribunal acknowledgement letter for OLT-26-000987 (063076 Dufferin County Road 3)",
     "2026-11-17", "olt_eastgarafraxa"),
    ("City of Markham", "Confidential updates on an OLT appeal of the heritage designation by-law for 7507 Kennedy Road "
     "(Ward 8) and an OLT appeal of a minor variance application by the York Catholic District School Board at 2188 Rodick Road (Ward 2)",
     "2026-11-10", "olt_markham"),
    ("Township of King", "Closed session: litigation matter, direction required, OLT-22-002262 (2472498 Ontario Inc., King Heights)",
     "2026-11-02", "olt_king"),
    ("City of Hamilton", "Closed session, LS26016: appeal to the Ontario Land Tribunal for 790 Rymal Road East \"for lack of "
     "decision\" on a zoning by-law amendment (ZAC-24-027) and draft plan of subdivision (25T-202406), Ward 6", "2026-12-01",
     "olt_hamilton_dec1"),
    ("Township of Southgate", "Staff report CAO2026-027, 271 Main Street East, Dundalk: appeal to the OLT, with council asked "
     "to direct which option staff pursue", "2026-12-02", "olt_southgate_dec2"),
    ("Township of King", "Closed session: litigation matter, direction required, OLT-23-001221 (Bushland Heights)", "2026-12-07",
     "olt_king_dec7"),
    ("City of Brampton", "Closed session: OLT appeal OLT-26-000444, 6875 and 6899 Mayfield Road", "2026-12-09", "olt_brampton"),
    ("Town of Georgina", "Closed session: OLT appeals OLT-26-001070 and 001071 (0 Timberbank Square) and OLT-26-001050 and "
     "001051 (61, 75 and 95 Holmes Point Road)", "2026-12-09", "olt_georgina"),
    ("City of Hamilton", "Confidential report LS26018(a): appeal to the OLT on applications UHOPA25004 and RHOPA25005 \"to "
     "Expand the Urban Boundary to Include White Church Lands\"", "2026-12-11", "olt_hamilton_dec11"),
    ("Township of Clearview", "By-law 26-82, a zoning by-law for 3001 County Road 124 presented with an explanatory note on the "
     "Ontario Land Tribunal decision", "2026-12-14", "olt_clearview"),
    ("City of Pickering", "Confidential memorandum: appeal by 705 Kingston Road Ltd., OLT-25-000595 (OPA 24-003/P and zoning "
     "amendment A 05/24), with a consultant delegation from Loopstra Nixon LLP", "2026-12-14", "olt_pickering"),
    ("Haldimand County", "Closed session: verbal update on OLT-26-001069, 7977 Highway 3 West, Dunnville", "2026-12-14",
     "olt_haldimand_dec14"),
    ("Town of Cobourg", "Mayor's motion on 202 Second Street: \"the Ontario Land Tribunal has ruled in favour of the Town\", and "
     "staff are directed not to take part in mediation, negotiation or settlement discussions with the proponents", "2026-12-16",
     "olt_cobourg"),
    ("Township of Southgate", "Correspondence: OLT-26-001056 notice of hearing for February 24, 2027", "2026-12-16",
     "olt_southgate_dec16"),
]

# Councils whose fall 2026 agenda packages carried the "Review of the Ontario Land Tribunal and Enhancing Deference to
# Municipal Planning Decisions" resolution as correspondence, and which councils' resolutions the package names.
OLT_DEFERENCE = [
    ("Haldimand County", "2026-11-09", "from the Town of Whitby", "olt_haldimand"),
    ("Municipality of North Grenville", "2026-11-03", "from the Township of Blandford-Blenheim and the Town of Ingersoll", "olt_northgrenville"),
    ("Township of Georgian Bluffs", "2026-11-04", "from the Town of Cobourg, with correspondence from the Township of Puslinch", "olt_georgianbluffs"),
    ("Municipality of North Perth", "2026-11-09", "", "olt_northperth"),
    ("Township of East Garafraxa", "2026-11-17", "from the City of Guelph, the City of Port Colborne, the Town of Cobourg, "
     "the Township of Blandford-Blenheim and the Township of East Zorra-Tavistock", "olt_eg_info"),
    ("Town of Grand Valley", "2026-12-08", "the City of Port Colborne's support of the Town of Ingersoll's resolution", "olt_grandvalley"),
    ("Town of Bradford West Gwillimbury", "2026-12-15", "from the Town of Whitby, recommended to be received and supported",
     "olt_bradford_dec15"),
]


def _housing_cta(root: str) -> str:
    return (f'<div class="cta"><p><strong>See OLT settlements, rezonings and subdivisions the week they reach council.</strong> '
            f'The Land Development &amp; Housing edition of Council Radar reads the agendas of {councils_read()} Ontario councils every morning '
            f'and sends one email each Monday, each item with a link to the council\'s own document.</p>'
            f'<a class="btn primary" href="mailto:councilradaron@gmail.com?subject=Free%20trial%20issue%20-%20Housing" data-start>Get a free trial issue</a>'
            f'<a class="btn secondary" href="{root}housing.html">See the housing edition</a></div>')


def olt_at_council(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    d = lambda s: date.fromisoformat(s).strftime("%B %-d")  # noqa: E731
    rows = "".join(f"<tr><td>{_muni(c, c, slugs, root)}</td><td>{_e(what)}</td><td>{d(when)} {_src(k)}</td></tr>"
                   for c, what, when, k in sorted(OLT_MATTERS, key=lambda r: r[2], reverse=True))
    defer = "".join(f"<li>{_muni(c, c, slugs, root)}, {d(when)}{(', ' + _e(frm)) if frm else ''}. {_src(k)}</li>"
                    for c, when, frm, k in OLT_DEFERENCE)
    faq = [("How does an Ontario Land Tribunal appeal reach a council agenda?",
            "Usually as a closed-session item. Councils list Tribunal matters under the Municipal Act exception for litigation or "
            "potential litigation, including matters before administrative tribunals, then report settlements in open session, "
            "as Ottawa did for 2175 Prince of Wales Drive on November 12, 2026."),
           ("Who can appeal a Committee of Adjustment decision to the OLT?",
            "Bradford West Gwillimbury's November 25, 2026 Committee of Adjustment notice says the applicant, the minister or a "
            "specified person or public body that has no interest in the matter may appeal the decision to the Ontario Land Tribunal."),
           ("What is the OLT deference resolution councils are passing around?",
            "A resolution titled \"Review of the Ontario Land Tribunal and Enhancing Deference to Municipal Planning Decisions\". "
            "This fall it arrived as correspondence on at least seven agendas Council Radar reads, carrying resolutions from councils "
            "including Whitby, Cobourg, Guelph, Port Colborne, Blandford-Blenheim, East Zorra-Tavistock and Ingersoll."),
           ("Where are OLT decisions published?",
            "On the Ontario Land Tribunal's own website, which municipal planning notices such as Kitchener's point residents to. "
            "Council Radar tracks the council side: when an appeal, settlement or instruction appears on an agenda.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{len({r[0] for r in OLT_MATTERS})}</strong><span>councils with OLT matters on agendas, Nov to mid-Dec 2026</span></div>
<div class="stat"><strong>{len(OLT_DEFERENCE)}</strong><span>agendas carrying the OLT "deference" resolution</span></div>
<div class="stat"><strong>{councils_read()}</strong><span>Ontario councils read every morning</span></div>
</div>
<p>The Ontario Land Tribunal (OLT) hears appeals of planning decisions, from Committee of Adjustment rulings to official plan and zoning amendments. {_src("olt_bradford", "olt_site")} Before a Tribunal hearing or settlement, the matter often passes through council: a closed-session instruction, a settlement report, or a staff update. This page lists the ones that reached the councils Council Radar reads in November and December 2026, from the agendas themselves.</p>

<h2>OLT appeals and settlements on council agendas, November and December 2026</h2>
<table><thead><tr><th>Council</th><th>What the agenda shows</th><th>Meeting</th></tr></thead><tbody>{rows}</tbody></table>
<p>Closed-session items are listed under the Municipal Act exception for "litigation or potential litigation, including matters before administrative tribunals". {_src("olt_mississauga", "olt_markham")} The agenda tells you a matter is moving; the decision usually follows in open session or at the Tribunal.</p>

<h2>The OLT review resolution going council to council</h2>
<p>A resolution titled "Review of the Ontario Land Tribunal and Enhancing Deference to Municipal Planning Decisions" is circulating between councils. These agenda packages carried it as correspondence this fall (receipt is not the same as endorsement):</p>
<ul>{defer}</ul>

<h2>Why developers and their lawyers watch this</h2>
<ul>
<li><strong>Settlement instructions show where an appeal is heading.</strong> Mississauga's council took instructions on a revised proposed settlement of the NYX Tannery appeals on November 25, before any Tribunal ruling. {_src("olt_mississauga")}</li>
<li><strong>Old files come back.</strong> King's November 2 agenda carried OLT-22-002262, a file number from 2022. {_src("olt_king")}</li>
<li><strong>Small councils have Tribunal files too.</strong> Kincardine, East Garafraxa and Wasaga Beach all had OLT items in the same month. {_src("olt_kincardine", "olt_eastgarafraxa", "olt_wasaga")}</li>
<li><strong>Urban boundary fights go to the Tribunal.</strong> Hamilton's council took a confidential report on an appeal over expanding its urban boundary to include the White Church lands on December 11. {_src("olt_hamilton_dec11")}</li>
<li><strong>A Tribunal win can end talks.</strong> After the OLT ruled for the Town on 202 Second Street, Cobourg's mayor moved that staff not take part in any mediation or settlement discussions with the proponents. {_src("olt_cobourg")}</li>
</ul>
<p>Related: <a href="{root}housing.html">the Land Development &amp; Housing edition</a> · <a href="{root}guides/">all guides</a></p>
{_faq_html(faq)}
{_housing_cta(root)}
{_sources("olt_ottawa", "olt_mississauga", "olt_kincardine", "olt_wasaga", "olt_eastgarafraxa", "olt_markham", "olt_king",
          "olt_haldimand", "olt_northgrenville", "olt_georgianbluffs", "olt_northperth", "olt_eg_info", "olt_bradford", "olt_kitchener",
          "olt_hamilton_dec1", "olt_southgate_dec2", "olt_king_dec7", "olt_brampton", "olt_georgina", "olt_hamilton_dec11",
          "olt_clearview", "olt_pickering", "olt_haldimand_dec14", "olt_cobourg", "olt_southgate_dec16", "olt_grandvalley",
          "olt_bradford_dec15", "olt_site")}"""
    return _page("ontario-land-tribunal-council-agendas", "Ontario Land Tribunal appeals and settlements at council",
                 "Which Ontario councils had Ontario Land Tribunal appeals, settlements and instructions on their agendas in "
                 "November and December 2026, and the OLT review resolution councils are circulating. Every item sourced to the agenda.",
                 "Ontario Land Tribunal matters on council agendas",
                 "OLT appeals, settlements and closed-session instructions from Ontario council agendas, November and December 2026, each linked to the council's own document.",
                 body, today, crumb="OLT matters at council", faq=faq)


S.update({
    "dc_cambridge": ("City of Cambridge, Council agenda, December 1, 2026 (item 5.6, report 26-022-CFS)",
                     _ESC.format("cambridge", "9fb442c5-4197-46e6-b029-9b592fd25919", "Agenda", "English")),
    "dc_vaughan": ("City of Vaughan, Committee of the Whole (2) agenda, December 1, 2026 (item 4)",
                   _ESC.format("vaughan", "a36cccae-f468-4830-94be-2a38a9555330", "Agenda", "English")),
    "dc_oshawa": ("City of Oshawa, Planning and Development Services Committee agenda, November 30, 2026 (report PDSC-26-04)",
                  _ESC.format("oshawa", "b622ca9a-610a-4fa4-bc5c-f6951f4343db", "Agenda", "English")),
    "dc_oakville": ("Town of Oakville, Council Information Packages, November 25, 2026 (staff memo 1.2)",
                    _ESC.format("oakville", "cf5a154c-c4e3-43d2-bdc8-4b501cb25d23", "Agenda", "English")),
    "dc_orangeville": ("Town of Orangeville, Council agenda, November 23, 2026 (closed item 4.2, CPS-2026-059)",
                       _ESC.format("orangeville", "800295f6-932d-4867-b0cc-4debe413fbe9", "Agenda", "English")),
    "dc_renfrew": ("Town of Renfrew, Special Council agenda, November 24, 2026 (closed item 3.1)",
                   _ESC.format("renfrew", "ec9f41e9-721e-47f2-bb1d-2dfde9040366", "Agenda", "English")),
    "dc_westelgin": ("Municipality of West Elgin, Special Council agenda, November 12, 2026 (item 6.3)",
                     _ESC.format("westelgin", "3a37fbe5-600e-4fd4-a71b-5d8ae1e614db", "Agenda", "English")),
    "dc_grey": ("County of Grey, Committee of the Whole agenda, November 12, 2026 (item 6.g, report CAOR-CW-30-26)",
                _ESC.format("grey", "ef5ef752-bbd6-4b77-84a2-e1da85b27b66", "Agenda", "English")),
    "dc_stthomas": ("City of St. Thomas, Council meeting, November 9, 2026 (minutes)",
                    _ESC.format("stthomas", "70480a5e-df45-4410-89b8-7e350815bd58", "PostMinutes", "English")),
    "dc_markham": ("City of Markham, General Committee agenda, November 3, 2026 (York Region communications)",
                   _ESC.format("markham", "8d901821-3268-4be3-9ad8-224bc8479e32", "Merged", "English")),
    "dc_woolwich": ("Township of Woolwich, Council agenda, November 3, 2026 (Breslau staging plan)",
                    _ESC.format("woolwich", "c0c43de9-ffc3-4ae0-8de9-bdbdc5699614", "Merged", "English")),
})

# (council, what the agenda shows, meeting date, kind, source key). Wording from the agenda packages themselves.
DC_ITEMS = [
    ("City of Cambridge", "Recommended motion: approve the annual indexing of the City's development charges by 3.2%, "
     "effective December 1, 2026 (report 26-022-CFS)", "2026-12-01", "Rates", "dc_cambridge"),
    ("City of Vaughan", "Request for Development Charge Deferral Agreement Extension, a report of the Deputy City Manager, "
     "Corporate Services, City Treasurer and Chief Financial Officer", "2026-12-01", "Deferral", "dc_vaughan"),
    ("City of Oshawa", "Development Charge By-law Amendment for Temporary Sales Offices (PDSC-26-04): By-law 91-2024 exempts "
     "temporary buildings for up to three years, and the report notes sales offices are often needed longer", "2026-11-30",
     "By-law amendment", "dc_oshawa"),
    ("Town of Oakville", "Staff memo: Finance Department, Development Charges Background Study, November 18, 2026",
     "2026-11-25", "Background study", "dc_oakville"),
    ("Town of Orangeville", "Closed session: Development Charges By-law OLT Appeal Update (CPS-2026-059)", "2026-11-23",
     "OLT appeal", "dc_orangeville"),
    ("Town of Renfrew", "Closed session: Development Charge Reduction Program Grant Update", "2026-11-24",
     "Provincial program", "dc_renfrew"),
    ("Municipality of West Elgin", "Motion directing the Treasurer to report on the history and implementation of "
     "Development Charges By-law 2024-85, including the timeline between the by-law taking effect and the start of collection",
     "2026-11-12", "By-law review", "dc_westelgin"),
    ("County of Grey", "Report CAOR-CW-30-26: Funding Approval Update on the County's Development Charge Reduction Program "
     "submission, received for information", "2026-11-12", "Provincial program", "dc_grey"),
    ("City of St. Thomas", "Council approved changing the applicant to Oakstone Developments Inc. for Community Improvement Plan "
     "incentives at 4 West Pearl Street, including a Development Charge Grant", "2026-11-09", "Grant", "dc_stthomas"),
    ("City of Markham", "York Region communication received: Canada-Ontario Partnership to Build and Development Charge "
     "Reduction Program, update", "2026-11-03", "Provincial program", "dc_markham"),
    ("Township of Woolwich", "Breslau staging plan endorsed subject to a fiscal plan that may include outside funding to "
     "substantially supplement the Township's Development Charge reserves", "2026-11-03", "Growth staging", "dc_woolwich"),
]


def dev_charges(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    d = lambda s: date.fromisoformat(s).strftime("%B %-d")  # noqa: E731
    items = sorted(DC_ITEMS, key=lambda r: r[2], reverse=True)
    rows = "".join(f"<tr><td>{_muni(c, c, slugs, root)}</td><td>{_e(kind)}</td><td>{_e(what)}</td><td>{d(when)} {_src(k)}</td></tr>"
                   for c, what, when, kind, k in items)
    n_prog = sum(1 for r in DC_ITEMS if r[3] == "Provincial program")
    faq = [("How often do Ontario councils change development charges?",
            "Rates move between by-laws too. Cambridge's December 1, 2026 agenda recommends indexing its development charges by "
            "3.2%, effective that day, \"in accordance with the City's Development Charges By-laws\"."),
           ("Can a development charge be deferred?",
            "Some councils enter deferral agreements. Vaughan's Committee of the Whole considers a request to extend a development "
            "charge deferral agreement on December 1, 2026."),
           ("Can a development charges by-law be appealed?",
            "Yes. Orangeville's November 23, 2026 agenda lists a closed-session update on an Ontario Land Tribunal appeal of its "
            "Development Charges By-law."),
           ("What is the Development Charge Reduction Program?",
            f"A program councils report on as funding from senior governments. In November 2026 it appeared on {n_prog} agendas "
            "Council Radar reads, including Grey County's funding approval update and a York Region communication to Markham "
            "titled \"Canada-Ontario Partnership to Build and Development Charge Reduction Program\".")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{len(DC_ITEMS)}</strong><span>development charge items on council agendas, Nov to Dec 1, 2026</span></div>
<div class="stat"><strong>3.2%</strong><span>Cambridge's recommended indexing, effective Dec 1, 2026</span></div>
<div class="stat"><strong>{councils_read()}</strong><span>Ontario councils read every morning</span></div>
</div>
<p>Development charges are the fees Ontario municipalities levy on new construction to pay for growth-related infrastructure, set out in each council's development charges by-law. Changes reach council in many forms: annual indexing, background studies for a new by-law, amendments and exemptions, deferral agreements, grants, appeals to the Ontario Land Tribunal, and reports on provincial and federal programs that offset them. This page lists the ones on the agendas Council Radar read from November 3 to December 1, 2026, each linked to the council's own document.</p>

<h2>Development charge items on council agendas</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Type</th><th>What the agenda shows</th><th>Meeting</th></tr></thead><tbody>{rows}</tbody></table></div>

<h2>What to watch for</h2>
<ul>
<li><strong>Indexing dates.</strong> Cambridge's indexing takes effect December 1, 2026, the same day council votes on it. {_src("dc_cambridge")}</li>
<li><strong>Background studies come before new by-laws.</strong> Oakville's information package carried a November 18 memo on its Development Charges Background Study. {_src("dc_oakville")}</li>
<li><strong>Exemptions get rewritten.</strong> Oshawa is amending its by-law because temporary sales offices often stay longer than its three-year exemption. {_src("dc_oshawa")}</li>
<li><strong>Collection can lag the by-law.</strong> West Elgin asked its Treasurer to explain the gap between By-law 2024-85 taking effect and the start of collection. {_src("dc_westelgin")}</li>
<li><strong>Appeals and deferrals run in closed session or committee first.</strong> {_src("dc_orangeville", "dc_vaughan")}</li>
</ul>
<p>Related: <a href="{root}guides/ontario-land-tribunal-council-agendas/">OLT matters on council agendas</a> · <a href="{root}housing.html">the Land Development &amp; Housing edition</a> · <a href="{root}guides/">all guides</a></p>
{_faq_html(faq)}
{_housing_cta(root)}
{_sources(*[r[4] for r in items])}"""
    return _page("development-charges-council-agendas", "Ontario development charges on council agendas, Nov 2026",
                 "Development charge indexing, background studies, by-law amendments, deferral agreements, OLT appeals and "
                 "reduction-program updates on Ontario council agendas, November to December 1, 2026. Every item sourced.",
                 "Development charges on Ontario council agendas",
                 "Indexing, new by-laws, exemptions, deferrals and appeals from Ontario council agendas, each linked to the council's own document.",
                 body, today, crumb="Development charges at council", faq=faq)


# --- Housing Accelerator Fund and housing funding on council agendas (chief of staff, 2026-11-27) ---
S.update({
    "haf_markham_dsc": ("City of Markham, Development Services Committee agenda, November 3, 2026 (item 8.1)",
                        _ESC.format("markham", "e66dec2e-e341-4fb1-8a16-58c1efe1e515", "Merged", "English")),
    "haf_markham_min": ("City of Markham, Development Services Committee minutes, November 3, 2026 (deputations)",
                        _ESC.format("markham", "e66dec2e-e341-4fb1-8a16-58c1efe1e515", "PostMinutes", "English")),
    "haf_markham_cc": ("City of Markham, Council agenda, November 10, 2026 (item 7.2.3)",
                       _ESC.format("markham", "a1c9d196-93f3-4e0b-9557-74b55051c0ec", "Merged", "English")),
    "haf_mississauga": ("City of Mississauga, Council agenda, November 25, 2026 (correspondence item 14.1.1)",
                        _ESC.format("mississauga", "b8d22c9c-7009-4716-ba20-fe9fb33fa902", "Agenda", "English")),
    "haf_kitchener": ("City of Kitchener, Planning and Strategic Initiatives Committee agenda, November 30, 2026 (item 7.2, DSD-2026-403)",
                      _ESC.format("kitchener", "dd38ce04-e03e-472e-88b6-2c92e6b10aa8", "Agenda", "English")),
    "haf_london": ("City of London, Planning and Environment Committee agenda, December 1, 2026 (consent item 2.1)",
                   _ESC.format("london", "2a144f09-6219-415d-bc7b-b8a03040ed62", "Agenda", "English")),
    "haf_tweed": ("Municipality of Tweed, Council agenda, November 26, 2026 (correspondence item 13.12)",
                  _ESC.format("tweed", "5025f619-fde2-4663-874c-cb937da99ea5", "Agenda", "English")),
})

# (council, what the agenda shows, meeting date, program, source key). Wording from the agenda packages themselves.
HAF_ITEMS = [
    ("City of London", "Staff report \"Housing Accelerator Fund - 2026 Annual Update\", on the consent agenda",
     "2026-12-01", "Housing Accelerator Fund", "haf_london"),
    ("City of Kitchener", "Quarterly report DSD-2026-403 on significant planning applications and the Housing Pledge, with "
     "\"Attachment B - Housing Accelerator Fund Projects Q4 2026\"", "2026-11-30", "Housing Accelerator Fund", "haf_kitchener"),
    ("Municipality of Tweed", "Ministry of Infrastructure and AMO webinar notice on the Municipal Housing Infrastructure Program, "
     "non-development charge municipalities stream", "2026-11-26", "Municipal Housing Infrastructure Program", "haf_tweed"),
    ("City of Mississauga", "A letter dated September 29, 2026 from Mayor Parrish \"regarding receiving the fourth installment of "
     "the Housing Accelerator Fund (HAF)\"", "2026-11-25", "Housing Accelerator Fund", "haf_mississauga"),
    ("City of Markham", "Council receives the November 3 report \"CMHC Housing Accelerator Fund Update\" and the deputation on it",
     "2026-11-10", "Housing Accelerator Fund", "haf_markham_cc"),
    ("City of Markham", "Report \"CMHC Housing Accelerator Fund Update\" with appendices on the status of HAF initiatives and "
     "milestones, the second annual HAF reporting update and HAF financials", "2026-11-03", "Housing Accelerator Fund",
     "haf_markham_dsc"),
]


def haf_at_council(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    d = lambda s: date.fromisoformat(s).strftime("%B %-d")  # noqa: E731
    items = sorted(HAF_ITEMS, key=lambda r: r[2], reverse=True)
    rows = "".join(f"<tr><td>{_muni(c, c, slugs, root)}</td><td>{_e(prog)}</td><td>{_e(what)}</td><td>{d(when)} {_src(k)}</td></tr>"
                   for c, what, when, prog, k in items)
    n_councils = len({r[0] for r in HAF_ITEMS if r[3] == "Housing Accelerator Fund"})
    faq = [("How do Housing Accelerator Fund updates reach council?",
            "As staff reports and correspondence. Markham's Development Services Committee received a report titled \"CMHC Housing "
            "Accelerator Fund Update\" on November 3, 2026, with appendices on the status of HAF initiatives and milestones, the "
            "second annual HAF reporting update and HAF financials, and council received it on November 10."),
           ("Do residents speak to HAF reports?",
            "Sometimes. Markham's November 3, 2026 minutes record a deputant asking about the Housing Accelerator Fund, "
            "\"particularly surrounding Council's decision to not allow four units per residential property, as of right.\""),
           ("Are HAF funds paid in installments?",
            "Mississauga's November 25, 2026 council agenda lists a September 29 letter from Mayor Parrish about receiving \"the "
            "fourth installment of the Housing Accelerator Fund (HAF)\"."),
           ("Which other housing funding programs show up on agendas?",
            "Provincial programs too. Tweed's November 26, 2026 agenda carried a Ministry of Infrastructure and AMO notice about "
            "the Municipal Housing Infrastructure Program's stream for non-development charge municipalities.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{n_councils}</strong><span>councils with Housing Accelerator Fund items, Nov 3 to Dec 1, 2026</span></div>
<div class="stat"><strong>4th</strong><span>HAF installment noted on Mississauga's Nov 25 agenda</span></div>
<div class="stat"><strong>{councils_read()}</strong><span>Ontario councils read every morning</span></div>
</div>
<p>The Housing Accelerator Fund (HAF) is the federal program, run by CMHC, that funds municipalities for initiatives meant to speed up housing approvals. Councils report on it in staff updates, annual reporting and correspondence, and the same agendas carry provincial housing infrastructure programs. This page lists the HAF and housing funding items on the agendas Council Radar read from November 3 to December 1, 2026, each linked to the council's own document.</p>

<h2>Housing funding items on council agendas</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Program</th><th>What the agenda shows</th><th>Meeting</th></tr></thead><tbody>{rows}</tbody></table></div>

<h2>What to watch for</h2>
<ul>
<li><strong>Annual reporting season.</strong> Markham's report included its second annual HAF reporting update, and London's committee takes a 2026 annual update on December 1. {_src("haf_markham_dsc", "haf_london")}</li>
<li><strong>HAF projects travel with planning reports.</strong> Kitchener attaches its HAF project list to the quarterly report on significant planning applications. {_src("haf_kitchener")}</li>
<li><strong>Zoning permissions come up.</strong> The Markham deputation tied HAF to council's decision on four units per residential property. {_src("haf_markham_min")}</li>
</ul>
<p>Related: <a href="{root}guides/development-charges-council-agendas/">development charges on council agendas</a> · <a href="{root}guides/ontario-land-tribunal-council-agendas/">OLT matters on council agendas</a> · <a href="{root}housing.html">the Land Development &amp; Housing edition</a></p>
{_faq_html(faq)}
{_housing_cta(root)}
{_sources(*sorted({r[4] for r in items} | {"haf_markham_min"}))}"""
    return _page("housing-accelerator-fund-council-agendas", "Housing Accelerator Fund on Ontario council agendas, Nov 2026",
                 "Housing Accelerator Fund updates, annual reports, installments and provincial housing infrastructure programs on "
                 "Ontario council agendas, November to December 1, 2026. Every item sourced.",
                 "The Housing Accelerator Fund on Ontario council agendas",
                 "HAF updates, annual reports and installments from Ontario council agendas, each linked to the council's own document.",
                 body, today, crumb="Housing Accelerator Fund at council", faq=faq)


# --- Bill 140 (Building Ontario Faster Act, 2026) on council agendas (chief of staff, 2026-12-16) ---
S.update({
    "b140_ola": ("Legislative Assembly of Ontario, Bill 140, Building Ontario Faster Act, 2026 (Royal Assent, S.O. 2026, c. 14)",
                 "https://www.ola.org/en/legislative-business/bills/parliament-44/session-1/bill-140/status"),
    "b140_cornwall": ("City of Cornwall, Council agenda, November 9, 2026 (resolution 2026-18-Council Members)",
                      _ESC.format("cornwall", "753d1700-f4bd-4e09-ba24-296856807b01", "Agenda", "English")),
    "b140_thamescentre": ("Municipality of Thames Centre, Council agenda addendum, November 9, 2026 (item 11.6, PDS-065-26)",
                          _ESC.format("thamescentre", "c1a6af02-5ecd-42fc-b8f7-d1af98c5fdcf", "Addendum", "English")),
    "b140_lincoln_sm": ("Town of Lincoln, Council information package, November 13, 2026 (item 1.9)",
                        _ESC.format("lincoln", "a2bae4ab-778d-4440-8fb4-676ed9b06442", "Agenda", "English")),
    "b140_saugeen": ("Town of Saugeen Shores, Council Meeting - Planning minutes, November 23, 2026",
                     _ESC.format("saugeenshores", "e74759aa-4c56-4585-9f6e-97403eab76a3", "PostMinutes", "English")),
    "b140_eastgara": ("Township of East Garafraxa, Council agenda, November 24, 2026 (item 12.1.1)",
                      _ESC.format("eastgarafraxa", "049147e6-42af-4d19-a417-80c79df43f2a", "Agenda", "English")),
    "b140_lincoln_her": ("Town of Lincoln, Council information package, November 27, 2026",
                         _ESC.format("lincoln", "d4ae5784-74fb-48d5-a9a8-487540a58e68", "Agenda", "English")),
    "b140_clarington_cip": ("Municipality of Clarington, Council communications package, November 27, 2026 (item 3.2)",
                            _ESC.format("clarington", "2ab55a8f-a2fe-42d3-a99f-a3afd693b57b", "Agenda", "English")),
    "b140_oakville": ("Town of Oakville, Council agenda addendum, November 30, 2026 (item 13.5)",
                      _ESC.format("oakville", "babf56dc-a0cb-47d2-a381-134c9bba4b66", "Addendum", "English")),
    "b140_kingston": ("City of Kingston, Council agenda, December 1, 2026 (Report Number 27-028)",
                      _ESC.format("cityofkingston", "1889a14f-2951-46b5-b2c5-27ba24169ac2", "Agenda", "English")),
    "b140_tweed": ("Municipality of Tweed, Council agenda, December 8, 2026 (correspondence item 12.10)",
                   _ESC.format("tweed", "40949aec-83ea-4073-988e-97fc26282211", "Agenda", "English")),
    "b140_durham": ("Region of Durham, Council information package, December 11, 2026 (item 5.1)",
                    _ESC.format("durhamregion", "2f85cf69-5fc4-4f6b-9999-d1dd3e896280", "Agenda", "English")),
    "b140_clarington_pdc": ("Municipality of Clarington, Planning and Development Committee agenda, December 14, 2026 (item 6.1, PDS-083-26)",
                            _ESC.format("clarington", "0ed0d95d-8270-47fc-9fde-5bfe1ce3730f", "Agenda", "English")),
    "b140_clearview": ("Township of Clearview, Council agenda, December 14, 2026 (item 8.11)",
                       _ESC.format("clearview", "b27894ec-ce26-465a-8fc7-ed92cacd5aa5", "Agenda", "English")),
    "b140_newmarket": ("Town of Newmarket, Council agenda, December 14, 2026",
                       _ESC.format("newmarket", "7426f2e2-d910-4350-9d16-0b87abd75409", "Agenda", "English")),
    "b140_mcdougall": ("Municipality of McDougall, Council agenda, December 16, 2026 (correspondence)",
                       _ESC.format("mcdougall", "9af02a7d-c34f-4724-bae4-8e0c58e41cbb", "Agenda", "English")),
})

# Counted from the agenda packages Council Radar read, November 9 to December 16, 2026 (data/excerpts).
BILL140_COUNCILS, BILL140_MEETINGS = 40, 50

# (council, what the agenda shows, meeting date, schedule or topic, source key). Wording from the agenda packages themselves.
BILL140_ITEMS = [
    ("Municipality of McDougall", "A correspondence package on Bill 140: Stone Mills' request to extend the consultation period, "
     "Wawa's resolution RC26202, the Town of Caledon's response letter, a \"Bill 140 Premier Ford Letter\", and Wasaga Beach's Schedule 16 "
     "resolution", "2026-12-16", "Several", "b140_mcdougall"),
    ("Township of Clearview", "Councillor Brooks' support resolution on ERO Notice 026-1114: Schedule 7 would repeal section 17.5 "
     "of the Environmental Assessment Act, \"which currently requires landfill proponents to obtain written support from the host "
     "municipality\" and adjacent municipalities within 3.5 km", "2026-12-14", "Schedule 7 (landfills)", "b140_clearview"),
    ("Municipality of Clarington", "Staff report PDS-083-26, \"Proposed Changes to Municipal Support Requirements for Landfill "
     "Projects in Bill 140\", on the consent agenda", "2026-12-14", "Schedule 7 (landfills)", "b140_clarington_pdc"),
    ("Town of Newmarket", "A written deputation on ERO 026-1167 and Bill 140", "2026-12-14", "General", "b140_newmarket"),
    ("Region of Durham", "Town of Petrolia's November 30 resolution supporting the Municipality of North Grenville's Bill 140 "
     "resolution", "2026-12-11", "General", "b140_durham"),
    ("Municipality of Tweed", "Town of Caledon correspondence on Bill 140: its response letter and a \"Bill 140 Premier Ford Letter\"", "2026-12-08",
     "General", "b140_tweed"),
    ("City of Kingston", "Report 27-028 on changes \"Proposed through Bill 140\" to the Regional Conservation Authority framework, "
     "the Planning Act, the Ontario Heritage Act and municipal electricity shareholders, with comments to the Province on ERO "
     "Notices 026-1067, 026-1070 and 026-1075 due December 6", "2026-12-01", "Planning Act, heritage, utilities", "b140_kingston"),
    ("Town of Oakville", "Staff report on the PULSE Report and Bill 140: implications for the Town and Oakville Enterprises "
     "Corporation", "2026-11-30", "Schedule 16 (utilities)", "b140_oakville"),
    ("Town of Lincoln", "Town comments on ERO 026-1090, Heritage Framework Transformation: proposed amendments to the Ontario "
     "Heritage Act, Schedule 17 of the Building Ontario Faster Act, 2026", "2026-11-27", "Schedule 17 (heritage)",
     "b140_lincoln_her"),
    ("Municipality of Clarington", "Town of Wasaga Beach resolution requesting amendments to Schedule 16 of Bill 140 \"to Preserve "
     "Municipal Representation on Utility Boards\"", "2026-11-27", "Schedule 16 (utilities)", "b140_clarington_cip"),
    ("Township of East Garafraxa", "Dufferin County briefing note on Bill 140 and ERO Notice 026-1056, \"Proposed Removal of "
     "Municipal Consent for New Large Landfills\"", "2026-11-24", "Schedule 7 (landfills)", "b140_eastgara"),
    ("Town of Saugeen Shores", "At the planning meeting on a battery storage zoning by-law, a council member \"asked whether "
     "changes introduced through Bill 140 affect any environmental rights or protections applicable to the project\"",
     "2026-11-23", "Environmental rights", "b140_saugeen"),
    ("Town of Lincoln", "Township of Stone Mills resolution asking the Province to pause the consultation and extend the "
     "deadline for municipal submissions on Bill 140", "2026-11-13", "Consultation period", "b140_lincoln_sm"),
    ("Municipality of Thames Centre", "Staff report PDS-065-26, Bill 140 Building Ontario Faster Act, 2026, recommended to be "
     "received for information", "2026-11-09", "General", "b140_thamescentre"),
    ("City of Cornwall", "Council resolution expressing concern about \"the proposed removal of municipal support requirements for "
     "new large landfill developments\" and proposed Environmental Bill of Rights changes", "2026-11-09",
     "Schedule 7 (landfills), environmental rights", "b140_cornwall"),
]


def bill_140(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    d = lambda s: date.fromisoformat(s).strftime("%B %-d")  # noqa: E731
    items = sorted(BILL140_ITEMS, key=lambda r: r[2], reverse=True)
    rows = "".join(f"<tr><td>{_muni(c, c, slugs, root)}</td><td>{_e(topic)}</td><td>{_e(what)}</td><td>{d(when)} {_src(k)}</td></tr>"
                   for c, what, when, topic, k in items)
    faq = [("What is Bill 140?",
            "The Building Ontario Faster Act, 2026, an omnibus bill sponsored by the Minister of Red Tape Reduction. The Legislative "
            "Assembly lists it as having received Royal Assent as Chapter 14 of the Statutes of Ontario, 2026. Clearview's December "
            "14 resolution says the Government of Ontario introduced it on October 27, 2026."),
           ("Why are councils passing resolutions about it?",
            "Mostly over Schedule 7. Clearview's resolution says it repeals section 17.5 of the Environmental Assessment Act, which "
            "requires landfill proponents to obtain written support from the host municipality, and adjacent municipalities within "
            "3.5 km, before a comprehensive environmental assessment. Cornwall, Clarington and Dufferin County raised the same point."),
           ("Does Bill 140 touch planning and heritage?",
            "Yes, according to council reports. Kingston's Report 27-028 covers changes proposed through Bill 140 to the Planning Act, "
            "the Ontario Heritage Act and the conservation authority framework, and Lincoln commented on Schedule 17's Ontario "
            "Heritage Act amendments."),
           ("What about municipally owned utilities?",
            "Schedule 16 drew resolutions too. Wasaga Beach asked for amendments \"to Preserve Municipal Representation on Utility "
            "Boards\", and Oakville staff reported on what the PULSE Report and Bill 140 mean for Oakville Enterprises Corporation.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{BILL140_COUNCILS}</strong><span>councils with Bill 140 items on their agendas, Nov 9 to Dec 16, 2026</span></div>
<div class="stat"><strong>{BILL140_MEETINGS}</strong><span>meetings that listed a Bill 140 report, resolution or letter</span></div>
<div class="stat"><strong>{councils_read()}</strong><span>Ontario councils read every morning</span></div>
</div>
<p>Bill 140, the Building Ontario Faster Act, 2026, changed several provincial statutes at once. {_src("b140_ola")} Since early November it has appeared in Ontario council packages week after week: staff reports on what it means locally, resolutions asking the Province to change it, and the same resolutions circulated from council to council. This page lists the Bill 140 items Council Radar found on the agendas it read, each linked to the council's own document.</p>

<h2>Bill 140 items on council agendas</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Schedule or topic</th><th>What the agenda shows</th><th>Meeting</th></tr></thead><tbody>{rows}</tbody></table></div>

<h2>What to watch for</h2>
<ul>
<li><strong>Landfill siting.</strong> The repeal of the municipal "willing host" support requirement is the change councils object to most often. {_src("b140_clearview", "b140_cornwall", "b140_clarington_pdc")}</li>
<li><strong>Planning and heritage reports.</strong> Larger municipalities are taking staff reports on the Planning Act and Ontario Heritage Act changes and filing comments on the related ERO notices. {_src("b140_kingston", "b140_lincoln_her")}</li>
<li><strong>Utility boards.</strong> Municipal shareholders of local distribution companies are weighing Schedule 16. {_src("b140_oakville", "b140_clarington_cip")}</li>
<li><strong>Energy projects.</strong> The bill is already coming up in questions on battery storage zoning. {_src("b140_saugeen")}</li>
</ul>
<p>Related: <a href="{root}guides/development-charges-council-agendas/">development charges on council agendas</a> · <a href="{root}guides/ontario-land-tribunal-council-agendas/">OLT matters on council agendas</a> · <a href="{root}guides/municipal-support-resolution/">municipal support resolutions</a> · <a href="{root}housing.html">the Land Development &amp; Housing edition</a></p>
{_faq_html(faq)}
{_housing_cta(root)}
{_sources(*(["b140_ola"] + sorted({r[4] for r in items})))}"""
    return _page("bill-140-building-ontario-faster-act", "Bill 140, Building Ontario Faster Act: council agendas",
                 "How Ontario councils are responding to Bill 140, the Building Ontario Faster Act, 2026: landfill support, "
                 "planning, heritage and utility board changes, from council agendas. Every item sourced.",
                 "Bill 140, the Building Ontario Faster Act, on Ontario council agendas",
                 "Staff reports, resolutions and letters on Bill 140 from Ontario council agendas, each linked to the council's own document.",
                 body, today, crumb="Bill 140 at council", faq=faq)


S.update({
    "sbtl_mcdougall_nov": ("Municipality of McDougall, Council agenda, November 18, 2026 (item 18.10)",
                           _ESC.format("mcdougall", "d36cda8a-4780-4039-bcff-8a03d39fd046", "Agenda", "English")),
    "sbtl_arch_info": ("Township of The Archipelago, agenda, November 19, 2026 (item 5.6)",
                       _ESC.format("thearchipelago", "ad8f79e6-f009-4708-adf8-81c4b643521d", "Agenda", "English")),
    "sbtl_arch_res": ("Township of The Archipelago, Council agenda, November 20, 2026 (item 15.5)",
                      _ESC.format("thearchipelago", "f604a387-86ab-4777-92af-eaa5be236b30", "Merged", "English")),
    "sbtl_hamilton": ("City of Hamilton, Council communications, November 27, 2026 (CWCL 423-2026)",
                      _ESC.format("hamilton", "7edb4831-0cbe-4c94-8d56-8a7f88639c35", "Agenda", "English")),
    "sbtl_kitchener": ("City of Kitchener, Council information package, November 27, 2026 (item 2.1)",
                       _ESC.format("kitchener", "5cc382c9-d61e-4b10-9820-b6d91a7bd9b0", "Agenda", "English")),
    "sbtl_durham": ("Region of Durham, Council information package, November 27, 2026 (item 5.5)",
                    _ESC.format("durhamregion", "028e65cd-2c88-4df2-b03b-56c41442dd71", "Agenda", "English")),
    "sbtl_guelph": ("City of Guelph, Council information items, November 27, 2026 (item 3.1)",
                    _ESC.format("guelph", "df87e214-2e66-4b3d-927e-678ec88ba46a", "Agenda", "English")),
    "sbtl_georgianbluffs": ("Township of Georgian Bluffs, Council agenda, December 2, 2026 (item 9.2.10)",
                            _ESC.format("georgianbluffs", "2a8d5ca6-8f4b-4d82-8efb-2ccb4434873e", "Agenda", "English")),
    "sbtl_eastgara": ("Township of East Garafraxa, Council agenda, December 8, 2026 (items 2.3.1 and 3.1.1)",
                      _ESC.format("eastgarafraxa", "20f2ca1a-d2bc-48eb-aee8-52999a3adb77", "Agenda", "English")),
    "sbtl_tweed": ("Municipality of Tweed, Council agenda, December 8, 2026 (item 12.12.1)",
                   _ESC.format("tweed", "40949aec-83ea-4073-988e-97fc26282211", "Agenda", "English")),
    "sbtl_huronshores": ("Municipality of Huron Shores, Council agenda, December 9, 2026 (item 9.14)",
                         _ESC.format("huronshores", "29a5baaf-8353-4b88-bcb6-8725c8446c21", "Agenda", "English")),
    "sbtl_clearview": ("Township of Clearview, Council agenda, December 14, 2026 (item 8.10)",
                       _ESC.format("clearview", "b27894ec-ce26-465a-8fc7-ed92cacd5aa5", "Agenda", "English")),
    "sbtl_mcdougall_dec": ("Municipality of McDougall, Council agenda, December 16, 2026 (item 19.5)",
                           _ESC.format("mcdougall", "9af02a7d-c34f-4724-bae4-8e0c58e41cbb", "Agenda", "English")),
    "sbtl_barrie": ("City of Barrie, Circulation List, December 23, 2026 (item C.5)",
                    _ESC.format("barrie", "3283178f-8667-4c58-9bce-c416aee1a6c9", "Agenda", "English")),
})

# Counted from the agenda packages Council Radar read, November 16 to December 23, 2026 (data/excerpts).
SBTL_COUNCILS, SBTL_MEETINGS = 24, 27

# (council, what the agenda shows, meeting date, kind, source key). Wording from the agenda packages themselves.
SBTL_ITEMS = [
    ("City of Barrie", "Letter from the Township of Springwater dated December 15, 2026, with its resolution C472-2026 on the line. "
     "The listing does not show Springwater's position", "2026-12-23", "Correspondence", "sbtl_barrie"),
    ("Municipality of McDougall", "Correspondence item \"Hydro One Sudbury–Barrie transmission line\": The Archipelago's "
     "resolution and the Town of Parry Sound's resolution 2026-145 supporting it on route selection", "2026-12-16",
     "Supporting resolution", "sbtl_mcdougall_dec"),
    ("Township of Clearview", "Councillor Brooks' resolution to \"support the Township of The Archipelago and other neighboring "
     "municipalities\" and ask Hydro One for \"a clear and transparent explanation\" of how the corridor alternatives were "
     "identified, and to prioritize avoiding impacts on private property, prime agricultural land and sensitive lands. The agenda "
     "does not show the vote", "2026-12-14", "Supporting resolution, on agenda", "sbtl_clearview"),
    ("Municipality of Huron Shores", "The Archipelago's resolution, \"Hydro One Sudbury to Barrie Transmission Line Project\", "
     "in correspondence", "2026-12-09", "Correspondence", "sbtl_huronshores"),
    ("Township of East Garafraxa", "The Archipelago's resolution, on the same agenda as an IESO presentation on South Georgian "
     "Bay/Muskoka regional electricity planning", "2026-12-08", "Correspondence", "sbtl_eastgara"),
    ("Municipality of Tweed", "The Archipelago's \"Request of Support Resolution\" on route selection and municipal impacts",
     "2026-12-08", "Request for support", "sbtl_tweed"),
    ("Township of Georgian Bluffs", "The Archipelago's resolution on route selection and municipal impacts, on the consent agenda",
     "2026-12-02", "Correspondence", "sbtl_georgianbluffs"),
    ("City of Hamilton", "CWCL 423-2026: the Archipelago resolution \"Respecting Hydro One Sudbury Barrie Transmission Line "
     "Project Route Selection and Municipal Impacts\"", "2026-11-27", "Correspondence", "sbtl_hamilton"),
    ("City of Kitchener", "Information package item 2.1, the Archipelago resolution on the project", "2026-11-27",
     "Correspondence", "sbtl_kitchener"),
    ("Region of Durham", "The Archipelago's resolution \"passed at their Council meeting held on November 20, 2026\"",
     "2026-11-27", "Correspondence", "sbtl_durham"),
    ("City of Guelph", "Information item 3.1, the Archipelago resolution on the project", "2026-11-27", "Correspondence",
     "sbtl_guelph"),
    ("Township of The Archipelago", "Resolution 15.5: the corridor \"includes portions of the Township of The Archipelago, "
     "primarily within Wards 5 and 6, potentially affecting private properties\" and the environment", "2026-11-20",
     "Originating resolution", "sbtl_arch_res"),
    ("Township of The Archipelago", "Information item 5.6, \"Sudbury Barrie Transmission Line\"", "2026-11-19", "Report",
     "sbtl_arch_info"),
    ("Municipality of McDougall", "Hydro One environmental planner on \"Sudbury Barrie Transmission Line Project - Route "
     "Alternatives\"; Seguin Township resolution 2026-265, \"Opposition to Proposed Route\"; minutes of three SBTL Task Force "
     "meetings (Sept 23, Oct 21 and Nov 16, 2026) with Hydro One's response; a document on injurious affection along "
     "high-voltage transmission corridors", "2026-11-18", "Hydro One presentation, task force", "sbtl_mcdougall_nov"),
]


def sudbury_barrie_line(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    d = lambda s: date.fromisoformat(s).strftime("%B %-d")  # noqa: E731
    items = sorted(SBTL_ITEMS, key=lambda r: r[2], reverse=True)
    rows = "".join(f"<tr><td>{_muni(c, c, slugs, root)}</td><td>{_e(kind)}</td><td>{_e(what)}</td><td>{d(when)} {_src(k)}</td></tr>"
                   for c, what, when, kind, k in items)
    faq = [("What is the Sudbury-Barrie transmission line?",
            "A Hydro One project under a Class Environmental Assessment. Council resolutions describe it as approximately 300 "
            "kilometres of new 500-kilovolt transmission infrastructure between the Hanmer Transformer Station near Sudbury and "
            "the Essa Transformer Station near Barrie."),
           ("Why are councils passing resolutions about it?",
            "Over route selection. The Township of The Archipelago's November 20, 2026 resolution says the corridor includes parts "
            "of its Wards 5 and 6, potentially affecting private properties. It was circulated to councils across Ontario. "
            "The Town of Parry Sound backed it in resolution 2026-145, Clearview had a supporting resolution on its December 14 "
            "agenda, and Springwater sent Barrie its own resolution on the line, dated December 15."),
           ("What are councils asking Hydro One for?",
            "The resolution on Clearview's December 14 agenda asks Hydro One to explain, with technical documentation, how it narrowed the study area to the "
            "current corridor alternatives, to prioritize avoiding impacts on private property, prime agricultural land and "
            "environmentally sensitive lands, and to assess impacts on municipal interests such as land use, roads and "
            "emergency services."),
           ("Is there a municipal task force?",
            "McDougall's November 18, 2026 agenda includes the minutes of three Sudbury Barrie Transmission Line Task Force meetings "
            "(September 23, October 21 and November 16, 2026), its terms of reference and a Hydro One response, alongside a Hydro One "
            "presentation on route alternatives and Seguin Township's resolution opposing the proposed route.")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{SBTL_COUNCILS}</strong><span>councils with the Sudbury-Barrie line on their agendas, Nov 16 to Dec 23, 2026</span></div>
<div class="stat"><strong>{SBTL_MEETINGS}</strong><span>meetings that listed a presentation, resolution or letter on it</span></div>
<div class="stat"><strong>500 kV</strong><span>about 300 km from Hanmer TS near Sudbury to Essa TS near Barrie</span></div>
</div>
<p>Hydro One's Sudbury-Barrie Transmission Line Project, about 300 km of new 500-kilovolt line, is under a Class Environmental Assessment. {_src("sbtl_clearview", "sbtl_arch_res")} Since mid-November, a resolution from the Township of The Archipelago on route selection and municipal impacts has travelled from council to council, councils along the corridor have passed their own resolutions, and Hydro One has presented route alternatives. This page lists what Council Radar found on the agendas it read, each linked to the council's own document.</p>

<h2>Sudbury-Barrie line items on council agendas</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>Kind</th><th>What the agenda shows</th><th>Meeting</th></tr></thead><tbody>{rows}</tbody></table></div>

<h2>What to watch for</h2>
<ul>
<li><strong>Route selection.</strong> A resolution on Clearview's December 14 agenda, backing The Archipelago, asks Hydro One to publish the rationale and evaluation criteria behind the corridor alternatives. {_src("sbtl_clearview", "sbtl_arch_res")}</li>
<li><strong>Opposition along the route.</strong> Seguin Township passed a resolution opposing the proposed route, and a municipal task force has met three times. {_src("sbtl_mcdougall_nov")}</li>
<li><strong>Supporting resolutions.</strong> The Town of Parry Sound backed The Archipelago in resolution 2026-145, and Clearview had a supporting resolution on its December 14 agenda, which doesn't show the vote. {_src("sbtl_clearview", "sbtl_mcdougall_dec")}</li>
<li><strong>Regional electricity planning.</strong> The IESO is presenting South Georgian Bay/Muskoka regional planning to councils at the same time. {_src("sbtl_eastgara")}</li>
</ul>
<p>Related: <a href="{root}guides/municipal-support-resolution/">municipal support resolutions</a> · <a href="{root}guides/where-ontario-councils-stand/">where Ontario councils stand on energy projects</a> · <a href="{root}guides/lt2-window-2/">LT2 Window 2</a> · <a href="{root}guides/bill-140-building-ontario-faster-act/">Bill 140 on council agendas</a></p>
{_faq_html(faq)}
{_cta(root, "Township of Clearview|Municipality of McDougall|Township of The Archipelago")}
{_sources(*sorted({r[4] for r in items}))}"""
    return _page("sudbury-barrie-transmission-line", "Sudbury-Barrie transmission line: council agendas",
                 "Hydro One's 500 kV Sudbury-Barrie transmission line on Ontario council agendas: route selection resolutions, "
                 "the Archipelago resolution, Hydro One presentations and the municipal task force. Every item sourced.",
                 "Hydro One's Sudbury-Barrie transmission line on Ontario council agendas",
                 "Route-selection resolutions, Hydro One presentations and task force minutes from Ontario council agendas, each linked to the council's own document.",
                 body, today, crumb="Sudbury-Barrie line at council", faq=faq)


# --- Data centre moratoriums (chief of staff, 2026-12-18) ---
# The status table is read from samples/datacentres-sample.md (the same board as site/data-centres.html), so one edit updates both.
S.update({
    "dcm_sec38": ("City of Toronto, interim control by-law for hyperscale data centres (Planning Act section 38, background file 291364)",
                  "https://www.toronto.ca/legdocs/mmis/2027/mm/bgrd/backgroundfile-291364.pdf"),
    "dcm_now": ("NOW Toronto, Toronto pauses large-scale AI data centre development for one year (December 12, 2026)",
                "https://nowtoronto.com/news/toronto-pauses-large-scale-ai-data-centre-development-one-year/"),
    "dcm_oakville": ("Town of Oakville, Notice of passing of Interim Control By-law 2026-129",
                     "https://www.oakville.ca/town-hall/news-notices/2026-planning-public-notices-archive/notice-of-passing-of-interim-control-by-law-2026-129/"),
    "dcm_prologis": ("Global News, Mississauga's data centre moratorium facing challenge from American company (November 16, 2026)",
                     "https://globalnews.ca/news/12150219/mississaugas-data-centre-moratorium-facing-challenge-american-company/"),
    "dcm_montcrest": ("Global News, Mississauga's data centre moratorium facing second challenge (November 18, 2026)",
                      "https://globalnews.ca/news/12155312/mississaugas-data-centre-moratorium-facing-second-challenge/"),
    "dcm_cw": ("CTV News, Appeal made to Ontario Land Tribunal on Centre Wellington's data centre moratorium (December 11, 2026)",
               "https://www.ctvnews.ca/kitchener/article/appeal-made-to-ontario-land-tribunal-on-centre-wellingtons-data-centre-moratorium/"),
    "dcm_province": ("CTV News, Ontario pushes back against data centre moratoriums (December 11, 2026)",
                     "https://www.ctvnews.ca/kitchener/article/ontario-pushes-back-against-data-centre-moratoriums/"),
    "dcm_playbook": ("McCarthy Tétrault, Ontario finalizes Data Centre Playbook",
                     "https://www.mccarthy.ca/en/insights/blogs/canadian-energy-perspectives/ontario-finalizes-data-centre-playbook-and-proposes-new-rate-class-for-data-centres"),
    "dcm_letter": ("Mainline Planning Services, cover letter for application OZ 25/21 W9 (posted by the City of Mississauga)",
                   "https://www.mississauga.ca/wp-content/uploads/2026/01/08125326/Cover-Letter-Transmittal-List-OZ-25-21-W9-December-2025.pdf"),
    "dcm_hindep": ("The Hamilton Independent, Councillor Nann revives AI data centre moratorium debate (December 4, 2026)",
                   "https://hamiltonindependent.ca/councillor-nann-revives-ai-data-centre-moratorium-debate-as-city-undertakes-200k-study/"),
    "dcm_miss_review": ("City of Mississauga, data centre policy review", "https://yoursay.mississauga.ca/data-centre-policy-review"),
    "dcm_hamilton": ("City of Hamilton, Planning Committee agenda, December 1, 2026 (item 12.1, PED26179, PED26192)",
                     _ESC.format("hamilton", "d0563948-8464-4568-a567-a13cd772f4e4", "Merged", "English")),
    "dcm_vaughan": ("City of Vaughan, Council agenda, December 15, 2026",
                    _ESC.format("vaughan", "5f578b86-1c7a-4b72-ab3b-995c046a9a58", "Agenda", "English")),
    "dcm_miss": ("City of Mississauga, Planning and Development Committee agenda, December 7, 2026 (item 6.3)",
                 _ESC.format("mississauga", "36043955-d0aa-488f-ab2a-aa1abeb51e8e", "PostAgenda", "English")),
    "dcm_bb": ("Township of Blandford-Blenheim, Council minutes, December 2, 2026 (item 8.b.3)",
               _ESC.format("blandfordblenheim", "4c0991fa-ca88-4913-a063-e23e7027e7ed", "PostMinutes", "English")),
    "dcm_ng": ("Municipality of North Grenville, Council agenda, November 3, 2026",
               _ESC.format("northgrenville", "2308f660-dc3c-411d-a6f4-7eb640280387", "Agenda", "English")),
})

# (council, what the agenda shows, meeting date, source key). Quoted wording is from the agenda text in data/excerpts.
DCM_ITEMS = [
    ("City of Vaughan", "A staff report, \"BACKGROUND: DATA CENTRES\", with an attachment on \"Municipal Responses to Data Centre "
     "Development in Ontario 2026\"", "2026-12-15", "dcm_vaughan"),
    ("City of Mississauga", "\"Data Centres Study Scope and Engagement Strategy\", with an appendix on \"Zones Permitting Data "
     "Centres\"", "2026-12-07", "dcm_miss"),
    ("Township of Blandford-Blenheim", "Oxford County planners' memo on \"Data Centre Land Use / Planning Considerations\", "
     "received as information", "2026-12-02", "dcm_bb"),
    ("City of Hamilton", "Notice of motion, \"Interim Control By-Law on Data Centres in Hamilton\", and the interim report on the "
     "City's AI data centres study", "2026-12-01", "dcm_hamilton"),
    ("Municipality of North Grenville", "Motion directing staff \"to prepare an Interim Control By-law, for a period of one (1) "
     "year\" on data centres. The agenda doesn't record the vote", "2026-11-03", "dcm_ng"),
]


def _pause_board() -> tuple[str, list[dict]]:
    """("As of" line, rows) from the data centres sample's pause table."""
    spec = importlib.util.spec_from_file_location("build_datacentres_html", config.ROOT / "samples" / "build_datacentres_html.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.board((config.ROOT / "samples" / "datacentres-sample.md").read_text())


def data_centre_moratoriums(today: date, slugs: dict, timeline) -> str:
    root = "../../"
    d = lambda s: date.fromisoformat(s).strftime("%B %-d")  # noqa: E731
    asof, board = _pause_board()
    paused = [r for r in board if r["status"].startswith("Paused")]
    appealed = [r for r in board if "appeal" in r["status"]]
    named = {_bare_council(c): c for c in slugs}
    muni = lambda who: _muni(who, named.get(who), slugs, root)  # noqa: E731
    status = "".join(f'<tr><td>{muni(r["who"])}</td><td>{_e(r["status"])}</td><td>{_e(r["detail"])} '
                     f'<a href="{_e(r["url"])}" rel="nofollow">[{_e(r["src"])}]</a></td></tr>' for r in board)
    agenda = "".join(f"<tr><td>{_muni(c, c, slugs, root)}</td><td>{_e(what)}</td><td>{d(when)} {_src(k)}</td></tr>"
                     for c, what, when, k in DCM_ITEMS)
    names = ", ".join(r["who"] for r in paused[:-1]) + " and " + paused[-1]["who"]
    faq = [("Which Ontario municipalities have paused data centres?",
            f"{names}, {asof[0].lower() + asof[1:].rstrip('.').replace(', from public reporting and city documents', '')}. "
            "Hamilton, Milton and Burlington voted pauses down, and Hamilton has a new motion coming in January."),
           ("How long can a data centre pause last?",
            "Most are interim control by-laws under section 38 of the Planning Act. One can last up to a year and be extended to "
            "a total of no more than two years. Oakville's runs until August 11, 2027."),
           ("Can a pause be appealed?",
            "Yes. Prologis and Montcrest Asset Management have appealed Mississauga's to the Ontario Land Tribunal, and an appeal "
            "of Centre Wellington's was reported on December 11, 2026."),
           ("Does the Province's Data Centre Playbook override these by-laws?",
            "The Playbook deals with electricity: a provincial assessment for data centres over 50 MW and a new rate class. Land use is "
            "still decided at council. The energy minister has called the local pauses \"short-sighted\".")]
    body = f"""
<div class="keyfacts">
<div class="stat"><strong>{len(paused)}</strong><span>municipalities with a pause we could source</span></div>
<div class="stat"><strong>{len(appealed)}</strong><span>pauses appealed to the Ontario Land Tribunal</span></div>
<div class="stat"><strong>Jan 12</strong><span>Hamilton's new motion is due at committee</span></div>
</div>
<p>Ontario sets the rules for connecting a data centre to the grid, but councils decide where one can be built, and since August several have pressed pause while they study the question. The usual tool is an interim control by-law, which stops a type of development for up to a year. {_src("dcm_sec38")} This page tracks who has paused, who said no, and which pauses are being fought at the Ontario Land Tribunal.</p>

<h2>Where each municipality stands</h2>
<div class="scroll"><table class="tbl"><thead><tr><th>Municipality</th><th>Status</th><th>Detail and source</th></tr></thead><tbody>{status}</tbody></table></div>
<p class="crumbs">{_e(asof)} NOW Toronto also lists Peterborough. {_src("dcm_now")} We haven't confirmed that one, so it isn't in the table.</p>

<h2>The Ontario Land Tribunal appeals</h2>
<ul>
<li><strong>Prologis, Mississauga.</strong> Prologis applied in 2025 for a two-storey, 220,000 sq. ft. data centre near Tenth Line and Argentia Road, then appealed about two months after the pause took effect in September. {_src("dcm_prologis", "dcm_letter")}</li>
<li><strong>Montcrest, Mississauga.</strong> Montcrest Asset Management, a Toronto real estate investment firm, filed a second challenge over its site near Eglinton Avenue East and Tahoe Boulevard. {_src("dcm_montcrest")}</li>
<li><strong>Centre Wellington.</strong> An appeal of the township's moratorium was reported on December 11. {_src("dcm_cw")}</li>
</ul>

<h2>Data centre items on council agendas</h2>
<p>From the agendas and minutes Council Radar read between November 3 and December 17, 2026, each linked to the council's own document.</p>
<div class="scroll"><table class="tbl"><thead><tr><th>Council</th><th>What the agenda shows</th><th>Meeting</th></tr></thead><tbody>{agenda}</tbody></table></div>

<h2>What to watch for</h2>
<ul>
<li><strong>Hamilton, January.</strong> Councillor Nann will ask the Planning Committee to have staff draft a one-year pause, six months after council rejected one 10-6. {_src("dcm_hindep")}</li>
<li><strong>Toronto, early 2027.</strong> Staff owe an interim report in the first quarter and a final one in the third. {_src("dcm_now")}</li>
<li><strong>Mississauga, spring to summer 2027.</strong> The City plans to bring recommendations to Council then. {_src("dcm_miss_review")}</li>
<li><strong>Oakville, August 2027.</strong> Its by-law expires on August 11 unless it's extended. {_src("dcm_oakville")}</li>
<li><strong>The Province.</strong> The final Playbook came out on November 30, and the energy minister is pushing back on local bans. {_src("dcm_playbook", "dcm_province")}</li>
</ul>
<p>Related: <a href="{root}data-centres.html">the Data Centres edition</a> · <a href="{root}guides/ontario-land-tribunal-council-agendas/">OLT matters on council agendas</a> · <a href="{root}guides/sudbury-barrie-transmission-line/">the Sudbury-Barrie transmission line</a></p>
{_faq_html(faq)}
<div class="cta"><p><strong>See the next pause before it's voted on.</strong> The Data Centres edition of Council Radar reads the agendas of {councils_read()} Ontario councils every morning and sends one email each Monday: pauses, zoning studies, site applications and servicing, each with a source link.</p><a class="btn primary" href="mailto:councilradaron@gmail.com?subject=Free%20trial%20issue%20-%20Data%20Centres" data-start data-edition="datacentres">Get two free trial issues</a><a class="btn secondary" href="{root}data-centres.html">See a sample issue</a></div>
{_sources(*[k for k in S if k.startswith("dcm_")])}"""
    return _page("data-centre-moratoriums-ontario", "Data centre moratoriums in Ontario: who has paused, who hasn't",
                 "Which Ontario municipalities have paused data centres, which voted a pause down, and which pauses are at the "
                 "Ontario Land Tribunal. Dated, with a source for each.",
                 "Data centre moratoriums in Ontario, municipality by municipality",
                 "Who has paused, who voted it down, and which pauses have been appealed, each with a source.",
                 body, today, crumb="Data centre moratoriums", faq=faq)


def _bare_council(name: str) -> str:
    """'City of Mississauga' -> 'Mississauga', to match the board's short names to council pages."""
    return re.sub(r"^(City|Town|Township|Municipality|County|Region) of ", "", name)


CATEGORY_LABELS = {"support_granted": "Support granted", "support_denied": "Support refused or not yet given",
                   "policy_protocol": "New protocol or criteria"}


def council_decisions(today: date, slugs: dict, items: list[dict]) -> str:
    """Every public council decision, newest month first. Rebuilt on every deploy from the tracker's public items,
    so it gains a new month section as decisions are published (14 days after subscribers get them)."""
    root = "../../"
    rows = sorted((i for i in items if i.get("meeting_date")), key=lambda i: i["meeting_date"], reverse=True)
    months: dict[str, list[dict]] = {}
    for i in rows:
        months.setdefault(i["meeting_date"][:7], []).append(i)
    sections = []
    for ym, its in months.items():
        label = date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y")
        lis = "".join(
            f'<li><strong>{_muni(i.get("municipality", ""), i.get("municipality"), slugs, root)}</strong>: {_e(i.get("headline"))}'
            f'<br><span class="m">{_e(CATEGORY_LABELS.get(i.get("category"), ""))}'
            f'{" · " + _e(i["technology"]) if i.get("technology") else ""}'
            f'{" · " + _e(str(i["capacity_mw"])) + " MW" if i.get("capacity_mw") else ""}'
            f'{" · " + _e(date.fromisoformat(i["meeting_date"][:10]).strftime("%B %-d")) if len(i["meeting_date"]) >= 10 else ""}'
            f'{" · " + chr(60) + "a href=" + chr(34) + _e(i["source_url"]) + chr(34) + " rel=" + chr(34) + "nofollow" + chr(34) + ">Source</a>" if i.get("source_url") else ""}</span></li>'
            for i in its)
        sections.append(f'<h2>{label} <span class="m">({len(its)})</span></h2><ul class="declist">{lis}</ul>')
    n_c = len({i.get("municipality") for i in rows})
    body = (f'<p>{len(rows)} public decisions from {n_c} councils so far, newest first. Subscribers get each one in the Monday '
            f'email; it appears here 14 days later. For every item with its full summary, see the '
            f'<a href="{root}tracker.html">municipal support tracker</a>.</p>'
            + "".join(sections) +
            f'<p>Related: <a href="{root}guides/where-ontario-councils-stand/">Where Ontario councils stand</a> · '
            f'<a href="{root}guides/lt2-window-2/">LT2 Window 2 guide</a></p>{_cta(root)}')
    html_ = _page("council-decisions", "Ontario council energy decisions, by month",
                  "Every public Ontario council decision on solar, wind, battery storage and gas projects, grouped by month, "
                  "with a source link for each. Updated as decisions are published.",
                  "Ontario council energy decisions, by month",
                  f"Support given, support refused and new rules on energy projects, month by month, from {councils_read()} Ontario councils.",
                  body, today, crumb="Council decisions by month")
    return html_.replace("</style>", ".declist{list-style:none;padding:0}.declist li{padding:.7rem 0;border-bottom:1px solid var(--line)}"
                         ".declist .m{display:block;color:var(--muted);font-size:.88rem;margin-top:.2rem}</style>", 1)


PAGES = [
    ("lt2-window-2", lt2_window_2, "IESO LT2 Window 2: dates, rules and municipal support",
     "When proposals are due, what's new compared with Window 1, and why council support decides which projects can bid."),
    ("lt2-window-1-results", lt2_window_1_results, "LT2 Window 1 results by municipality",
     "Every energy and capacity contract, where it is, its size and its price."),
    ("municipal-support-resolution", municipal_support, "Municipal support resolutions for IESO projects",
     "MRSPS versus blanket resolutions, how the process runs, and how councils handle it."),
    ("solar-and-battery-projects-ontario", solar_battery, "Solar farms and battery storage projects in Ontario",
     "Contracted projects by municipality, and recent council decisions on new proposals."),
    ("where-ontario-councils-stand", where_councils_stand, "Where Ontario councils stand on energy projects",
     "Wind refusals, solar and gas support, and councils with written rules."),
    ("wind-projects-ontario", wind_projects, "Wind farms and wind turbines in Ontario",
     "New wind contracts, repowering in Window 2, and where councils stand on wind."),
    ("agrivoltaics-ontario", agrivoltaics, "Agrivoltaics in Ontario",
     "Agrivoltaic projects with LT2 contracts and the farmland rules councils apply."),
    ("new-nuclear-ontario", new_nuclear, "New nuclear projects in Ontario",
     "Darlington SMRs, Wesleyville and Bruce C: size, status and host councils."),
    ("ontario-integrated-energy-plan", integrated_energy_plan, "Ontario's Integrated Energy Plan, explained",
     "What Energy for Generations commits to, and who carries it out."),
    ("long-lead-time-rfp", long_lead_time, "IESO Long Lead-Time RFP: deadline and council support",
     "Hydro and long-duration storage on 40-year contracts, and the council support each proposal needs."),
    ("ontario-land-tribunal-council-agendas", olt_at_council, "Ontario Land Tribunal matters on council agendas",
     "OLT appeals, settlements and the OLT review resolution, from November and December 2026 council agendas."),
    ("development-charges-council-agendas", dev_charges, "Development charges on Ontario council agendas",
     "Indexing, background studies, exemptions, deferrals and OLT appeals of development charges, from council agendas."),
    ("housing-accelerator-fund-council-agendas", haf_at_council, "The Housing Accelerator Fund on Ontario council agendas",
     "HAF updates, annual reports and installments, plus provincial housing infrastructure programs, from council agendas."),
    ("bill-140-building-ontario-faster-act", bill_140, "Bill 140, the Building Ontario Faster Act, on council agendas",
     "Landfill support, planning, heritage and utility board changes, and how 40 councils are responding."),
    ("sudbury-barrie-transmission-line", sudbury_barrie_line, "Hydro One's Sudbury-Barrie transmission line at council",
     "Route-selection resolutions, Hydro One presentations and the task force, from 23 councils' agendas."),
    ("data-centre-moratoriums-ontario", data_centre_moratoriums, "Data centre moratoriums in Ontario, by municipality",
     "Who has paused, who voted it down, and which pauses are being appealed at the Ontario Land Tribunal."),
    ("council-decisions", None, "Ontario council energy decisions, by month",
     "Every public council decision, month by month, with a source for each."),
]


def index_page(today: date) -> str:
    root = "../"
    items = "".join(f'<li><a href="{slug}/">{_e(t)}</a><p>{_e(d)}</p></li>' for slug, _, t, d in PAGES)
    main = (f'<main class="prose"><p class="crumbs"><a href="{root}index.html">Home</a> › Guides</p>'
            f'<h1>Guides to Ontario energy procurement and council support</h1>'
            f'<p class="lede">Plain-language guides for developers, consultants and lawyers working on IESO projects in Ontario, '
            f'built from IESO documents and council records.</p>'
            f'<p>Every project in the IESO\'s Long-Term 2 (LT2) procurement that sits on municipal land needs a support '
            f'resolution from that council before it can bid. These guides cover the Window 2 timeline and rules, who won '
            f'Window 1 and where, how municipal support resolutions work, where each Ontario council stands on solar, '
            f'wind, battery storage and gas, and the new nuclear projects at Darlington, Wesleyville and Bruce. Each fact links to the IESO document or council record it comes from, and the '
            f'pages are rebuilt every day from the same records Council Radar reads for its Monday email.</p>'
            f'<ul class="guides">{items}</ul>{_cta(root)}</main>')
    html_ = _shell("Guides: IESO LT2 and Ontario council support | Council Radar",
                   "Guides to IESO LT2 Window 2, Window 1 results, municipal support resolutions and where Ontario councils stand on energy projects.",
                   SITE_URL + "guides/", root, main, image=SITE_URL + "og/home.png")
    return html_.replace("</style>", GUIDE_CSS + "</style>", 1)


def write(today: date, council_slugs: dict[str, str], out_dir: Path | None = None, items: list[dict] | None = None) -> list[str]:
    """Write the guides and their index. council_slugs maps council name -> page slug (only councils with a page).
    Returns site-relative paths for the sitemap."""
    out_dir = out_dir or (config.ROOT / "site" / "guides")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    tl_path = config.ROOT / "data" / "lt2_timeline.json"
    timeline = json.loads(tl_path.read_text()) if tl_path.exists() else None
    paths = ["guides/"]
    (out_dir / "index.html").write_text(index_page(today))
    for slug, fn, _, _ in PAGES:
        p = out_dir / slug / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(council_decisions(today, council_slugs, items or []) if fn is None else fn(today, council_slugs, timeline))
        paths.append(f"guides/{slug}/")
    return paths
