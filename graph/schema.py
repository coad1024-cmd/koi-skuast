"""The four-level key of the J&K provider graph, and its buyers.

Mirrors the structure of a growing behaviour tree:

    depth 1  domain    -> the vocabulary entry's `category`
    depth 2  work      -> the vocabulary entry's `assetKey`     (what is bought)
    depth 3  region    -> Kashmir / Jammu / Ladakh
    depth 4  district  -> the intent's `landscapeGroup`         (where)

A request is (buyer, work, district). Its key is the path above. If every level
of the key already exists in KOI, the graph answers at once; if the walk falls
off the tree, the research agent has to write the missing branch.

Run `python3 graph/schema.py` to see what would be registered, and
`python3 graph/schema.py --apply` to register it in the node.
"""
import sys

import koi

# --- depth 1: domains --------------------------------------------------------
DOMAINS = {
    "orchard-health":    "Orchard health",
    "planting-material": "Planting material",
    "postharvest":       "Post-harvest and storage",
    "soil-water":        "Soil and water",
    "livestock-fibre":   "Livestock and fibre",
    "market-compliance": "Market and compliance",
    "finance-risk":      "Finance and risk",
}

# --- depth 2: the work people actually pay for -------------------------------
# (assetKey, display name, domain)
WORKS = [
    ("spray-contracting",     "Spray contracting",                        "orchard-health"),
    ("scab-advisory",         "Scab timing advisory",                     "orchard-health"),
    ("pruning-crew",          "Pruning and training crew",                "orchard-health"),
    ("pest-scouting",         "Pest and disease scouting",                "orchard-health"),
    ("hail-net-install",      "Hail net supply and installation",         "orchard-health"),
    ("pollination-service",   "Pollination and hive hire",                "orchard-health"),
    ("orchard-rejuvenation",  "Orchard rejuvenation",                     "orchard-health"),

    ("rootstock-supply",      "Certified clonal rootstock supply",        "planting-material"),
    ("nursery-plants",        "Registered nursery plant supply",          "planting-material"),
    ("nursery-certification", "Nursery registration and certification",   "planting-material"),
    ("tissue-culture",        "Tissue culture plantlets",                 "planting-material"),
    ("seed-supply",           "Certified seed supply",                    "planting-material"),

    ("ca-storage",            "Controlled atmosphere storage",            "postharvest"),
    ("cold-storage",          "Cold storage",                             "postharvest"),
    ("grading-packing",       "Grading and packing line",                 "postharvest"),
    ("packhouse-service",     "Pack house services",                      "postharvest"),
    ("walnut-processing",     "Walnut hulling, grading and processing",   "postharvest"),
    ("saffron-processing",    "Saffron drying, grading and packing",      "postharvest"),
    ("fruit-drying",          "Drying and dehydration",                   "postharvest"),

    ("soil-testing",          "Soil testing",                             "soil-water"),
    ("residue-testing",       "Pesticide residue testing",                "soil-water"),
    ("water-testing",         "Irrigation water testing",                 "soil-water"),
    ("micro-irrigation",      "Micro-irrigation design and installation", "soil-water"),
    ("borewell-lift",         "Borewell and lift irrigation",             "soil-water"),

    ("ai-breeding",           "Artificial insemination and breeding",     "livestock-fibre"),
    ("vet-service",           "Veterinary and herd health service",       "livestock-fibre"),
    ("wool-grading",          "Wool and pashmina grading",                "livestock-fibre"),
    ("feed-supply",           "Fodder and feed supply",                   "livestock-fibre"),
    ("fish-seed",             "Fish seed and hatchery supply",            "livestock-fibre"),

    ("apeda-registration",    "APEDA export registration support",        "market-compliance"),
    ("fssai-licensing",       "FSSAI licensing support",                  "market-compliance"),
    ("gi-certification",      "GI certification support",                 "market-compliance"),
    ("organic-certification", "Organic certification",                    "market-compliance"),
    ("market-linkage",        "Buyer linkage and mandi access",           "market-compliance"),
    ("transport-logistics",   "Cold chain transport",                     "market-compliance"),

    ("crop-insurance-survey", "Crop insurance survey and claim",          "finance-risk"),
    ("loan-dpr",              "DPR preparation and credit facilitation",  "finance-risk"),
    ("subsidy-application",   "Scheme subsidy application support",       "finance-risk"),
    ("fpo-formation",         "FPO formation and management",             "finance-risk"),
]

# --- depths 3 and 4: region and district -------------------------------------
# J&K UT has 20 districts; Ladakh UT has 2. SKUAST-Kashmir's mandate covers
# both — it runs KVKs at Leh, Kargil and Nyoma and stations at Zanaskar and
# Nyoma — so Ladakh is in the tree.
REGIONS = {
    "kashmir": ("Kashmir", [
        "Srinagar", "Budgam", "Anantnag", "Pulwama", "Shopian",
        "Kulgam", "Baramulla", "Bandipora", "Ganderbal", "Kupwara",
    ]),
    "jammu": ("Jammu", [
        "Jammu", "Samba", "Kathua", "Udhampur", "Reasi",
        "Rajouri", "Poonch", "Doda", "Ramban", "Kishtwar",
    ]),
    "ladakh": ("Ladakh", ["Leh", "Kargil"]),
}

# --- the buyer side ----------------------------------------------------------
BUYERS = {
    "grower":    "Fruit grower",
    "fpo":       "Farmer producer organisation",
    "packhouse": "Pack house operator",
    "exporter":  "Exporter",
    "insurer":   "Crop insurer",
    "coldstore": "Cold store operator",
    "nursery":   "Nursery operator",
    "block":     "Scheme block office",
    "livestock": "Livestock farmer",
}

BUYER_NOUN = {
    "grower":    "a fruit grower",
    "fpo":       "a farmer producer organisation",
    "packhouse": "a pack house operator",
    "exporter":  "an exporter",
    "insurer":   "a crop insurer",
    "coldstore": "a cold store operator",
    "nursery":   "a nursery operator",
    "block":     "a scheme block office",
    "livestock": "a livestock farmer",
}


# --- derived lookups ---------------------------------------------------------

def district_key(name):
    return name.strip().lower().replace(" ", "-")


DISTRICTS = {}          # district key -> (display name, region key)
for _rk, (_rname, _ds) in REGIONS.items():
    for _d in _ds:
        DISTRICTS[district_key(_d)] = (_d, _rk)

WORK_BY_KEY = {w[0]: {"name": w[1], "domain": w[2]} for w in WORKS}


def key_of(work, district):
    """The four-level key a request walks down."""
    w = WORK_BY_KEY.get(work)
    if not w:
        return None
    dk = district_key(district)
    d = DISTRICTS.get(dk)
    if not d:
        return None
    return [w["domain"], work, d[1], dk]


def labels_of(work, district):
    w = WORK_BY_KEY[work]
    dk = district_key(district)
    name, region = DISTRICTS[dk]
    return [DOMAINS[w["domain"]], w["name"], REGIONS[region][0], name]


# --- registration ------------------------------------------------------------

def apply(verbose=True):
    koi.require_node()
    have_vocab = {v.get("asset_key") or v.get("assetKey") for v in koi.vocabulary()}
    have_groups = {g.get("group_key") or g.get("groupKey") for g in koi.groups()}

    added_v = added_g = 0
    for key, name, domain in WORKS:
        if key in have_vocab:
            continue
        koi.add_vocabulary(key, name, category=domain)
        added_v += 1
        if verbose:
            print(f"  vocab  + {key:24s} {name}  [{domain}]")

    for dk, (name, region) in DISTRICTS.items():
        if dk in have_groups:
            continue
        koi.add_group(dk, f"{name}, {REGIONS[region][0]}")
        added_g += 1
        if verbose:
            print(f"  group  + {dk:24s} {name}, {REGIONS[region][0]}")

    print(f"\nregistered {added_v} work types, {added_g} districts "
          f"({len(have_vocab)} / {len(have_groups)} already present)")


def summary():
    print(f"{len(DOMAINS)} domains, {len(WORKS)} work types, "
          f"{len(REGIONS)} regions, {len(DISTRICTS)} districts, {len(BUYERS)} buyer kinds")
    print(f"=> {len(WORKS) * len(DISTRICTS)} possible leaves\n")
    for dkey, dname in DOMAINS.items():
        ws = [w for w in WORKS if w[2] == dkey]
        print(f"{dname} ({len(ws)})")
        for k, n, _ in ws:
            print(f"    {k:24s} {n}")
    print()
    for rk, (rname, ds) in REGIONS.items():
        print(f"{rname}: {', '.join(ds)}")


if __name__ == "__main__":
    if "--apply" in sys.argv:
        apply()
    else:
        summary()
        print("\n(dry run — pass --apply to register in KOI)")
