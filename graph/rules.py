"""The obligations that create demand, and the counts that are published.

Symbiocene's branches cite real law. Ours do too, but each rule carries a
verification status, and anything short of `verified` renders in the graph as an
explicit "unverified" condition rather than as a citation. See sources.md for how
each row was checked.

COUNTS holds the other half of the honest answer: where a register publishes how
many providers exist without naming any of them, the branch can still say how many
there are and where that number came from.
"""

VERIFIED = "verified"
NAMED = "named-unverified"      # the rule is referred to by a primary source; its own text is unread
UNVERIFIED = "unverified"       # believed to apply, not yet checked against anything

RULES = {
    "nursery-act": {
        "cite": "Nursery Registration Act (J&K)",
        "short": "Nursery Registration Act · planting material",
        "status": NAMED,
        "applies_to": ["nursery-plants", "rootstock-supply", "nursery-certification",
                       "tissue-culture"],
        "note": ("The NITI Aayog horticulture roadmap refers to 'the existing Nursery Act', "
                 "recommends amending it to align with the Model Seed Act, and states that "
                 "'Enforcement of Nursery Registration Act is essential'. The Act's own text "
                 "has not been read."),
        "url": "https://www.niti.gov.in/sites/default/files/2026-04/Roadmap-for-Horticulture-Development-in-the-UT-of-Jammu-and-Kashmir.pdf",
    },
    "jkcip": {
        "cite": "JKCIP, IFAD and Government of J&K, 2024-25 to 2030-31",
        "short": "JKCIP · ₹1,803 cr value-chain programme",
        "status": VERIFIED,
        "applies_to": ["fpo-formation", "market-linkage", "grading-packing",
                       "packhouse-service", "micro-irrigation", "subsidy-application"],
        "note": ("₹1,803 crore over seven years: IFAD ₹832 cr, GoJK ₹219 cr, beneficiary "
                 "contribution ₹379 cr, private sector ₹172 cr, banks ₹173 cr, convergence "
                 "₹28 cr. All 20 districts, 90 blocks. Supports 87 business-led enterprises "
                 "mentoring 1,117 individual enterprises."),
        "url": "https://jkcip.jk.gov.in/about/",
    },
    "hadp": {
        "cite": "Holistic Agriculture Development Programme, Agriculture Production Department, J&K",
        "short": "HADP · 29 projects, 171+ schemes",
        "status": VERIFIED,
        "applies_to": ["subsidy-application", "hail-net-install", "micro-irrigation",
                       "cold-storage", "ca-storage", "fpo-formation", "ai-breeding"],
        "note": ("29 integrated projects and 171+ schemes. Five-year targets: 287,910 jobs, "
                 "18,861 enterprises, 1.3 million families' livelihoods, ₹28,142 cr/yr added "
                 "to SGDP. Whether a subsidy requires an empanelled vendor is unverified."),
        "url": "https://hadp.jk.gov.in/",
    },
    "meity-agri": {
        "cite": "MeitY sanction 26(1)/2024-ESDA dated 17-03-2025",
        "short": "MeitY Agri-Excellence · amount disputed",
        "status": VERIFIED,
        "applies_to": ["scab-advisory", "pest-scouting", "saffron-processing"],
        "note": ("Application of Electronics & ICT in Himalayan Region Crop Management. "
                 "Press reporting says ₹42 crore over four years across six institutions; "
                 "CAIML's own projects page says ₹421 lakh for 2023-2025."),
        "url": "https://caiml.skuastk.org/projects.php",
    },
    "apeda-rcmc": {
        "cite": "APEDA registration (RCMC) for scheduled-product export",
        "short": "APEDA RCMC · export",
        "status": UNVERIFIED,
        "applies_to": ["apeda-registration", "residue-testing", "transport-logistics"],
        "note": "Believed to apply to fresh apple and walnut export. Primary text not read.",
        "url": "",
    },
    "fssai": {
        "cite": "FSSAI licensing for food processing",
        "short": "FSSAI licence · processing",
        "status": UNVERIFIED,
        "applies_to": ["fssai-licensing", "fruit-drying", "saffron-processing",
                       "walnut-processing"],
        "note": ("The NITI roadmap records over 2,000 registered food processing units in "
                 "J&K, of which only 11% work on horticulture. The licensing requirement "
                 "itself has not been checked against primary text."),
        "url": "",
    },
    "mrl-export": {
        "cite": "Maximum residue limits in the destination market",
        "short": "MRL · destination market",
        "status": UNVERIFIED,
        "applies_to": ["residue-testing", "spray-contracting", "apeda-registration"],
        "note": "Destination-specific. Not yet read for any market.",
        "url": "",
    },
    "crop-insurance": {
        "cite": "PMFBY / weather-based crop insurance in J&K",
        "short": "Crop insurance · coverage unverified",
        "status": UNVERIFIED,
        "applies_to": ["crop-insurance-survey"],
        "note": ("Whether apple is covered in J&K, and on what terms, has not been "
                 "established. This is the branch with no loss figure behind it."),
        "url": "",
    },
}


def rules_for(work):
    return [dict(key=k, **v) for k, v in RULES.items() if work in v["applies_to"]]


# --- published counts, where providers exist but are not named ---------------
# district key -> work key -> record
COUNTS = {}

_NURSERY_2025_26 = {
    # district: (nurseries, kanals, budded_above_3in, budded_below_3in, unbudded)
    "anantnag":  (9,   127.70, 210400,  11600,  167000),
    "bandipora": (5,    27.77,  22300,   2200,   40000),
    "baramulla": (14,  124.48, 224085,  24851,  286950),
    "budgam":    (15,  194.49, 177187,  61330,  236500),
    "kulgam":    (124, 573.13, 1309400, 43950,  919010),
    "kupwara":   (2,     8.09,   6400,   1200,   20900),
    "pulwama":   (30,  373.06, 489525, 131186,  389530),
    "shopian":   (1,     4.00,   3700,      0,    3000),
    "srinagar":  (3,   204.51, 142300,   5400,       0),
}

for _d, (_n, _k, _a3, _b3, _un) in _NURSERY_2025_26.items():
    for _w in ("nursery-plants", "rootstock-supply"):
        COUNTS.setdefault(_d, {})[_w] = {
            "count": _n,
            "unit": "registered private nurseries",
            "detail": (f"{_n} registered nurseries over {_k} kanals; "
                       f"{_a3:,} budded/grafted plants above 3 inches, {_b3:,} below, "
                       f"{_un:,} unbudded plants and seedlings"),
            "named": False,
            "source": "https://hortikashmir.jk.gov.in/NurseryRegistration.html",
            "source_note": ("Aggregate table loads. The per-district PDF and Excel lists "
                            "and the master list all return HTTP 404, so no nursery is "
                            "named publicly."),
            "as_of": "2025-26 registration cycle, read 2026-12-26",
        }

# Territory-wide figures, verified from the NITI roadmap PDF. These attach to every
# district of the relevant region rather than to one.
REGIONAL_COUNTS = {
    "ca-storage": {
        "count": 60,
        "unit": "controlled atmosphere stores",
        "detail": ("About 60 CA stores with 2.70 lakh tonnes capacity, all with integrated "
                   "pack houses and advanced graders, plus about 5 standalone integrated "
                   "pack houses. No unit-by-unit public list exists."),
        "named": False,
        "source": "NITI Aayog, Roadmap for Horticulture Development in the UT of J&K @ 2047, April 2026",
        "source_note": "Read directly from the PDF, p. ~3248 of extracted text.",
        "as_of": "April 2026",
        "scope": ["kashmir", "jammu"],
    },
    "grading-packing": {
        "count": 5,
        "unit": "standalone integrated pack houses",
        "detail": "About 5 standalone integrated pack houses, in addition to those inside CA stores.",
        "named": False,
        "source": "NITI Aayog horticulture roadmap @ 2047, April 2026",
        "source_note": "Read directly from the PDF.",
        "as_of": "April 2026",
        "scope": ["kashmir", "jammu"],
    },
    "nursery-plants": {
        "count": 454,
        "unit": "nurseries on the territory register",
        "detail": ("138 government nurseries (Kashmir 70, Jammu 68), mostly NHB-accredited, "
                   "and 316 registered private nurseries (Kashmir 290, Jammu 26). The Kashmir "
                   "department's own 2025-26 cycle reports 203 private nurseries, against the "
                   "roadmap's 290 for Kashmir; neither figure is reconciled."),
        "named": False,
        "source": "NITI Aayog horticulture roadmap @ 2047, April 2026",
        "source_note": "Read directly from the PDF.",
        "as_of": "April 2026",
        "scope": ["kashmir", "jammu"],
    },
    "fruit-drying": {
        "count": 220,
        "unit": "food processing units working on horticulture",
        "detail": ("Over 2,000 registered food processing units in J&K, of which only 11% "
                   "work on horticulture — about 220. None is named publicly."),
        "named": False,
        "source": "NITI Aayog horticulture roadmap @ 2047, April 2026",
        "source_note": "Derived from the roadmap's own '2,000+ units, 11%' statement.",
        "as_of": "April 2026",
        "scope": ["kashmir", "jammu"],
    },
}

# Registers that are announced and do not resolve. A branch landing here is a
# dead end, and says so.
DEAD_ENDS = {
    "nursery-plants": [
        ("https://hortikashmir.jk.gov.in/ per-district nursery lists",
         "All 18 per-district PDF and Excel links return HTTP 404, as does the master "
         "list Data/NRO/NROFinal 01-12-2026.pdf."),
        ("https://nnp.nhb.gov.in National Nursery Portal",
         "The whole subdomain returns HTTP 404."),
        ("https://horticultureportal.com/nursery/ (Jammu division)",
         "TLS certificate expired; times out after 60 s."),
    ],
}
DEAD_ENDS["rootstock-supply"] = DEAD_ENDS["nursery-plants"]


def counts_for(work, district, region):
    """Published aggregate for this work at this place, or None."""
    local = COUNTS.get(district, {}).get(work)
    if local:
        return local
    reg = REGIONAL_COUNTS.get(work)
    if reg and region in reg.get("scope", []):
        return reg
    return None


def dead_ends_for(work):
    return DEAD_ENDS.get(work, [])
