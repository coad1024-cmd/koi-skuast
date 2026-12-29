"""Demand side: what the funders pay for.

A gap is only visible if you have a list of what *should* be covered. This file
holds the funded programmes, each tied to the research lines its own published
text names — never to lines we think it ought to cover.

Two limits are recorded rather than papered over:

  * The HADP portal project list was inaccessible during the original review;
    the horticulture department now publishes a list of selected components.
  * SKUAST-K's own research-project registry is a stub holding two test records,
    so the university does not publish what it is funded to do.

Both cap how precisely demand can be measured, and both are shown on the graph.
"""

VERIFIED = "verified"
DISPUTED = "disputed"
UNPUBLISHED = "unpublished"

PROGRAMMES = {
    "hadp": {
        "name": "HADP — Holistic Agriculture Development Programme",
        "owner": "Agriculture Production Department, UT of J&K",
        "scale": "29 integrated projects, 171+ schemes; ₹5,013 cr across 20 districts",
        "status": VERIFIED,
        "granularity": "project",
        "lines": ["rootstock", "apiculture", "extension-adoption",
                  "postharvest", "forage-fodder"],
        "note": "CORRECTED 2026-12-26. We first recorded the 29 projects as "
                "unpublished, because hadp.jk.gov.in's project page errors and "
                "the Apex-Committee gist PDF 404s. The Implementation "
                "Guidelines for all 29 projects ARE published at "
                "https://hadp.jk.gov.in/pdfs/ig.pdf — 2 MB, 6,402 lines, "
                "naming SKUAST 98 times, linked from nowhere the project page "
                "points to. Verified directly. The guidelines assign SKUAST-K "
                "work: market-intelligence R&D budget paid to the institute "
                "'in annual equal instalments'; a standing seat on the "
                "Technical Committee scrutinising nursery and rootstock "
                "proposals; a Beekeeping Centre of Excellence with NBHM; and "
                "technical support for Integrated Farming/Livestock Systems "
                "through the KVKs. HADP runs only to FY 2026-27.",
        "url": "https://hadp.jk.gov.in/pdfs/ig.pdf",
    },
    "jkcip": {
        "name": "JKCIP — J&K Competitiveness Improvement in Agriculture",
        "owner": "IFAD + Government of J&K",
        "scale": "₹1,803 cr over 2024-25 to 2030-31, 20 districts, 90 blocks",
        "status": VERIFIED,
        "granularity": UNPUBLISHED,
        "lines": ["postharvest", "processing", "extension-adoption"],
        "note": "The horticulture department lists components including cold "
                "stores, processing units and integrated pack houses: "
                "https://dhpm.jk.gov.in/adminpanel/files/2026/08/128202678061138.pdf",
        "url": "https://jkcip.jk.gov.in/about/",
    },
    "meity-caiml": {
        "name": "MeitY — AI/ML centre at SKUAST-K (CAIML)",
        "owner": "Ministry of Electronics and Information Technology",
        "scale": "DISPUTED — press reports ₹42 cr / 4 years / 6 institutions; "
                 "CAIML's own projects page, same title and same PI, says "
                 "'Sanctioned Grant: 421 Lakhs' (₹4.21 cr)",
        "status": DISPUTED,
        "granularity": "programme",
        "lines": ["remote-sensing"],
        "note": "A tenfold discrepancy between the press figure and the host "
                "institution's own page, unreconciled.",
        "url": "https://caiml.skuastk.org/",
    },
    "dst-sprayer": {
        "name": "DST — intelligent sprayer",
        "owner": "Department of Science and Technology",
        "scale": "₹52.09 lakh, 2022-25, completed, patented",
        "status": VERIFIED,
        "granularity": "project",
        "lines": ["farm-machinery"],
        "url": "https://skuastkashmir.ac.in/",
    },
    "dst-saffron": {
        "name": "DST — saffron post-harvest grading",
        "owner": "Department of Science and Technology",
        "scale": "₹60 lakh, 2025-27",
        "status": VERIFIED,
        "granularity": "project",
        "lines": ["postharvest", "medicinal-plants"],
        "url": "https://skuastkashmir.ac.in/",
    },
    "anrf-animal": {
        "name": "ANRF — animal identification, behaviour and welfare",
        "owner": "Anusandhan National Research Foundation",
        "scale": "₹68.6 lakh, 2025-27",
        "status": VERIFIED,
        "granularity": "project",
        "lines": ["animal-health", "remote-sensing"],
        "url": "https://skuastkashmir.ac.in/",
    },
    "anrf-2": {
        "name": "ANRF — second sanctioned project",
        "owner": "Anusandhan National Research Foundation",
        "scale": "₹55 lakh, 2025-27",
        "status": VERIFIED,
        "granularity": UNPUBLISHED,
        "lines": [],
        "note": "Sanction and amount are on record; the subject is not "
                "published, so it cannot be tied to a research line.",
        "url": "https://skuastkashmir.ac.in/",
    },
    "icar": {
        "name": "ICAR — AICRP, KVK scheme, NAHEP/IDP, National Seed Project, ATIC",
        "owner": "Indian Council of Agricultural Research",
        "scale": "KVK scheme 100% GoI financed; AICRP and NAHEP/IDP headings listed",
        "status": VERIFIED,
        "granularity": UNPUBLISHED,
        "lines": ["rootstock", "extension-adoption"],
        "note": "SKUAST-K's registry lists AICRP, State-funded and "
                "GoI-sponsored headings and publishes no project records "
                "under any of them.",
        "url": "https://skuastkashmir.ac.in/DisplayDivisionPageInformation.aspx?id=503",
    },
}

# Lines no sanctioned programme on record pays for, with what that costs.
UNFUNDED = {
    "food-quality": "RCRQA exists as the one residue and quality centre, but no "
                    "sanctioned programme on record funds residue or MRL work. "
                    "Export consignments turn on it.",
    "insurance-pricing": "No sanctioned programme found. No published "
                         "per-hectare loss figure exists for apple scab in "
                         "Kashmir, so no premium, no spray-economics threshold "
                         "and no payout trigger can be calibrated.",
}

# Dead ends in the demand record itself.
DEMAND_DEAD_ENDS = [
    ("https://skuastkashmir.ac.in/ResearchProjects.aspx",
     "The university's research-project registry reports 'Total Research "
     "Projects: 2'. Both are test records — 'Ttesting Title' by 'mmuneer' "
     "(₹5,500, Submitted) and 'Cyber Extension Hub' by 'Dr. Abc' (₹500,000, "
     "Approved). The funder filter offers ICAR, DST, DBT, ICMR, SERB, ICFRI, "
     "J&K and Other; none returns a record."),
    ("https://hadp.jk.gov.in/projects",
     "The HADP project list returns 'Something went wrong!!!'. The 29 project "
     "names were not available there during the original review; the horticulture "
     "department subsequently published a list of selected components at "
     "https://dhpm.jk.gov.in/adminpanel/files/2026/08/128202678061138.pdf."),
]


def funded_lines():
    """Research lines some sanctioned programme names."""
    out = {}
    for pid, p in PROGRAMMES.items():
        for ln in p["lines"]:
            out.setdefault(ln, []).append(pid)
    return out


def programmes_for(line):
    return [dict(PROGRAMMES[p], id=p) for p in funded_lines().get(line, [])]
