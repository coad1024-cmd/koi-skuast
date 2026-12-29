"""Extract the SKUAST-K research ecosystem from the crawled site.

Supply side: what the university actually produces — patents with named
developers, publications, technologies with a TRL, divisions, the research
station network.

Nothing here is invented. Every record keeps the page it came from, and an
output whose research line cannot be told from its title lands in
"unclassified" rather than being forced into a bucket to make the tree fuller.

    ./venv/bin/python3 graph/ecosystem.py          # summary
    ./venv/bin/python3 graph/ecosystem.py --dump   # write ecosystem_seed.json
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE.parent / "ecosystem" / "raw-skuast-site.json"
OUT = HERE / "ecosystem_seed.json"

SITE = "https://skuastkashmir.ac.in/"

# --- disciplines -------------------------------------------------------------

DISCIPLINES = {
    "horticulture": "Horticulture",
    "plant-protection": "Plant protection",
    "food-science": "Food science & technology",
    "animal-fish": "Animal & fish sciences",
    "agri-engineering": "Agricultural engineering",
    "biotechnology": "Biotechnology",
    "forestry": "Forestry & environment",
    "sericulture": "Sericulture",
    "soil-water": "Soil & water",
    "social-extension": "Social science & extension",
    "ai-data": "AI, data & remote sensing",
}

# Research lines. The patterns are matched against an output's title; the first
# line that matches wins, so order is deliberate — specific before general.
LINES = [
    ("biopesticide", "Biopesticides & biocontrol", "plant-protection",
     r"\b(bio.?pesticide|biocontrol|trichoderma|pseudomonas|beauveria|"
     r"metarhizium|bio.?agent|antagonist)\b"),
    ("pest-trap", "Pest trapping & lures", "plant-protection",
     r"\b(lure|trap|pheromone|attractant)\b"),
    ("disease-mgmt", "Disease management", "plant-protection",
     r"\b(scab|blight|wilt|rot|mildew|canker|pathogen|fungicide|disease)\b"),
    ("insect-pest", "Insect pest management", "plant-protection",
     r"\b(aphid|mite|borer|weevil|insect|larva|moth|codling)\b"),
    ("gene-editing", "Gene editing & molecular breeding", "biotechnology",
     r"\b(crispr|gene.?edit|transgenic|marker.?assisted|genom|molecular breeding)\b"),
    ("tissue-culture", "Tissue culture & propagation", "biotechnology",
     r"\b(tissue culture|micropropagation|in vitro|callus|explant)\b"),
    ("rootstock", "Rootstock & planting material", "horticulture",
     r"\b(rootstock|scion|graft|budded|nursery|planting material|clonal)\b"),
    ("orchard-mgmt", "Orchard management & training systems", "horticulture",
     r"\b(orchard|pruning|training system|high.?density|canopy|trellis|"
     r"pollinat|thinning)\b"),
    ("cultivar", "Cultivar evaluation & varietal work", "horticulture",
     r"\b(cultivar|variety|varietal|germplasm|accession|clone|selection)\b"),
    ("postharvest", "Post-harvest handling & storage", "food-science",
     r"\b(post.?harvest|storage|shelf.?life|cold chain|controlled atmosphere|"
     r"\bca store|packag|grading|grader|sorting|precooling)\b"),
    ("processing", "Processing & value addition", "food-science",
     r"\b(process|value add|extract|powder|juice|jam|dry(ing)?|dehydrat|"
     r"ferment|beverage|confection|bakery|flour)\b"),
    ("food-quality", "Food quality, residue & safety", "food-science",
     r"\b(residue|pesticide residue|contaminan|adulterat|mycotoxin|"
     r"food safety|quality assurance|\bmrl\b)\b"),
    ("sheep-goat", "Sheep, goat & pashmina", "animal-fish",
     r"\b(sheep|goat|pashmina|wool|cashmere|ovine|caprine|ram|ewe)\b"),
    ("dairy-cattle", "Dairy & cattle", "animal-fish",
     r"\b(cattle|dairy|milk|bovine|cow|buffalo)\b"),
    ("poultry-fish", "Poultry & fisheries", "animal-fish",
     r"\b(poultry|chicken|broiler|layer|fish|trout|carp|aqua)\b"),
    ("animal-health", "Animal health & reproduction", "animal-fish",
     r"\b(vaccin|semen|embryo|oocyte|reproduct|veterinar|parasit|mastitis)\b"),
    ("farm-machinery", "Farm machinery & implements", "agri-engineering",
     r"\b(machine|mechine|implement|harvester|sprayer|thresher|tractor|mechaniz|"
     r"device|apparatus|equipment|cutter|dispenser|uprooter|transplanter|"
     r"eradicator|peeler|peeling|grader|peeling machine|hand.?held|portable)\b"),
    ("protected-cultivation", "Protected cultivation & structures", "agri-engineering",
     r"\b(polyhouse|greenhouse|net house|hail net|shade net|tunnel|structure)\b"),
    ("irrigation", "Irrigation & water management", "soil-water",
     r"\b(irrigat|water management|drip|sprinkler|watershed|moisture|drought|"
     r"rain ?water|water harvest)\b"),
    ("soil-fertility", "Soil fertility & nutrient management", "soil-water",
     r"\b(soil|fertili[sz]|nutrient|compost|manure|nitrogen|phosph|potash|"
     r"biofertili|vermicompost)\b"),
    ("climate", "Climate, phenology & carbon", "forestry",
     r"\b(climate|phenolog|carbon|warming|weather|glacier|snow|emission)\b"),
    ("forest-agroforest", "Forestry & agroforestry", "forestry",
     r"\b(forest|agroforest|poplar|willow|tree|silvicultur|plantation)\b"),
    ("medicinal-plants", "Medicinal & aromatic plants", "forestry",
     r"\b(medicinal|aromatic|saffron|lavender|essential oil|herb)\b"),
    ("sericulture-line", "Sericulture & silk", "sericulture",
     r"\b(sericultur|silk|mulberry|cocoon|bombyx)\b"),
    ("remote-sensing", "Remote sensing, GIS & modelling", "ai-data",
     r"\b(remote sensing|\bgis\b|satellite|mapping|model(ling|ing)?|"
     r"machine learning|artificial intelligence|deep learning|\bai\b|sensor)\b"),
    ("extension-adoption", "Extension, adoption & farm economics", "social-extension",
     r"\b(adoption|extension|training|knowledge|gender|farmer|livelihood|"
     r"socio.?econom|market|income)\b"),
    # lines the unclassified set revealed rather than ones we assumed
    ("walnut-nuts", "Walnut & nut crops", "horticulture",
     r"\b(walnut|almond|kernel|dehull|cracking|in.?shell)\b"),
    ("mushroom", "Mushroom cultivation", "horticulture",
     r"\b(mushroom|spawn|agaricus|pleurotus)\b"),
    ("molecular-methods", "Molecular methods & diagnostics", "biotechnology",
     r"\b(\brna\b|\bdna\b|nucleotide|polymorphism|primer|\bpcr\b|sequenc|"
     r"electrophoresis|polyacrylamide|assay|detection of)\b"),
    ("nano", "Nanotechnology formulations", "biotechnology",
     r"\b(nano)\b"),
    ("waste-valorisation", "Waste valorisation & bioenergy", "agri-engineering",
     r"\b(waste|pyrolys|biochar|keratin|aquatic weed|dal weed|briquett|"
     r"effluent|recycl)\b"),
    ("human-health", "Human health & nutraceuticals", "food-science",
     r"\b(cancer|diabet|nutraceutic|therapeut|capsule|hair growth|"
     r"antimicrobial|antioxidant|sanit|tumor|tumour|antifungal agent|"
     r"stem cell|receptor)\b"),
    # a third pass, driven by what was still unclassified rather than by guesswork
    ("apiculture", "Apiculture & bees", "animal-fish",
     r"\b(bee|bees|beekeep|apiar|apicultur|hive|honey|bumble)\b"),
    ("forage-fodder", "Forage, fodder & pasture", "soil-water",
     r"\b(forage|fodder|pasture|silage|rangeland|grassland)\b"),
    ("plant-stress", "Plant stress physiology & omics", "biotechnology",
     r"\b(salinity|salt tolerance|abiotic|drought tolerance|stress tolerance|"
     r"omics|homeostasis|cold stress|heat stress|aquaporin)\b"),
    ("animal-nutrition", "Animal nutrition & feed", "animal-fish",
     r"\b(feed system|feeding|ration|rumen|brooder|animal nutrition|"
     r"concentrate mixture)\b"),
]

# The patterns above are stems on purpose — "process" must catch "Processing",
# "value add" must catch "Value Addition", "irrigat" must catch "Irrigation". So
# each alternation is anchored at the start of a word and left open at the end.
LINE_BY_KEY = {k: {"key": k, "name": n, "discipline": d,
                   "re": re.compile(p.replace(r")\b", ")"), re.I)}
               for k, n, d, p in LINES}


def classify(title):
    """Return the research-line key for a title, or None if nothing matches."""
    t = title or ""
    for k, n, d, p in LINES:
        if LINE_BY_KEY[k]["re"].search(t):
            return k
    return None


# --- cleaning ----------------------------------------------------------------

def _clean(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def _title_case_name(s):
    """Patent developer names arrive as 'Dr Barakat Hussain', 'Dr. F A Mohiddin'."""
    s = _clean(s)
    s = re.sub(r"^(Dr\.?|Prof\.?|Mr\.?|Ms\.?|Mrs\.?)\s+", "", s, flags=re.I)
    # "Khalid Z. Masoodi" and "Khalid Z Masoodi" are one person; without this they
    # are two rows and the patent counts are split between them.
    s = re.sub(r"\b([A-Z])\.", r"\1", s)
    return _clean(s)


def _row(rec, *names):
    """The scraped tables have inconsistent headers across pages — 'Name of
    Technology' on one page and 'Name Technology' on the next."""
    for n in names:
        if n in rec and _clean(rec[n]):
            return _clean(rec[n])
    for k, v in rec.items():
        kk = re.sub(r"[^a-z]", "", k.lower())
        for n in names:
            if re.sub(r"[^a-z]", "", n.lower()) in kk:
                if _clean(v):
                    return _clean(v)
    return ""


# --- the station network -----------------------------------------------------

STATION_RE = re.compile(
    r"\b(Research Centre|Research Station|Research and Extension Station|"
    r"Research Institute|Krishi Vigyan Kendra|\bKVK\b|Research Sub Station)\b", re.I)

# districts and places that appear in station names
PLACES = {
    "balpora": "Shopian", "budgam": "Budgam", "zanaskar": "Kargil",
    "zanskar": "Kargil", "nyoma": "Leh", "kargil": "Kargil", "gurez": "Bandipora",
    "larnoo": "Anantnag", "sagam": "Anantnag", "khudwani": "Kulgam",
    "manasbal": "Ganderbal", "shalimar": "Srinagar", "wadura": "Baramulla",
    "shuhama": "Ganderbal", "leh": "Leh", "srinagar": "Srinagar",
    "pahalgam": "Anantnag", "kupwara": "Kupwara", "pulwama": "Pulwama",
    "baramulla": "Baramulla", "anantnag": "Anantnag", "ganderbal": "Ganderbal",
    "bandipora": "Bandipora", "shopian": "Shopian", "kulgam": "Kulgam",
    "malangpora": "Pulwama", "dooru": "Anantnag",
}


def place_of(name):
    low = name.lower()
    for p, d in PLACES.items():
        if re.search(r"\b" + re.escape(p), low):
            return d
    return None


# Research lines a station's own name declares. A station called "Ambri Apple
# Research Centre" is on the record as working on apple; one called "Mountain
# Agriculture Research and Extension Station" declares nothing specific, and we
# do not guess for it.
STATION_LINES = [
    (r"\bapple\b", ["cultivar", "orchard-mgmt"]),
    (r"\bapricot\b", ["cultivar", "postharvest"]),
    (r"\bdryland|karewa\b", ["irrigation", "soil-fertility"]),
    (r"\bpastoral|livestock\b", ["sheep-goat", "dairy-cattle"]),
    (r"\bfield crops?\b", ["cultivar", "soil-fertility"]),
    (r"\bsericultur|silk\b", ["sericulture-line"]),
    (r"\bresidual|residue\b", ["food-quality"]),
    (r"\bpollination\b", ["orchard-mgmt"]),
    (r"\bseed\b", ["rootstock"]),
]


def extract():
    raw = json.loads(RAW.read_text())
    eco = {"patents": [], "publications": [], "technologies": [],
           "units": [], "programmes": [], "people": {}}

    # patents --------------------------------------------------------------
    for rec in raw.get("patents", []):
        title = _row(rec, "Name of Technology", "Name Technology", "Title")
        dev = _title_case_name(_row(rec, "Developer"))
        if not title:
            continue
        eco["patents"].append({
            "title": title,
            "developer": dev or None,
            "patent_no": _row(rec, "PatentNo", "Patent No") or None,
            "date": _row(rec, "Patent Date") or None,
            "status": _row(rec, "Status") or None,
            "line": classify(title),
            "source": SITE + "PatentsDisplay.aspx",
        })

    # publications ---------------------------------------------------------
    for rec in raw.get("publications", []):
        title = _row(rec, "Title")
        if not title:
            continue
        eco["publications"].append({
            "title": title,
            "journal": _row(rec, "Journal Name") or None,
            "year": _row(rec, "Year of Publication", "Year Publication") or None,
            "rating": _row(rec, "Rating") or None,
            "line": classify(title),
            "source": SITE + "PublicationDisplay.aspx",
        })

    # technologies ---------------------------------------------------------
    for group, rows in (raw.get("technologies") or {}).items():
        for rec in rows or []:
            title = _row(rec, "Name of Technology", "Name Technology")
            if not title:
                continue
            eco["technologies"].append({
                "title": title,
                "group": group.replace("___", "-").replace("_", " "),
                "developer": _title_case_name(_row(rec, "Developer")) or None,
                "trl": _row(rec, "TRL") or None,
                "year": _row(rec, "Year") or None,
                "line": classify(title),
                "source": SITE + "TechnologiesDeveloped.aspx?id=" + group.replace("___", " & ").replace("_", " "),
            })

    # units from the division pages ----------------------------------------
    dv = raw.get("division_text") or {}
    counts = collections.Counter()
    for lines in dv.values():
        counts.update({_clean(x) for x in lines})
    chrome = {k for k, c in counts.items() if c >= max(2, len(dv) * 0.8)}

    seen = set()
    for page, lines in dv.items():
        pid = re.sub(r"\D", "", page) or page
        for ln in lines:
            s = _clean(ln)
            if not s or s in chrome or len(s) > 110 or len(s) < 8:
                continue
            if not STATION_RE.search(s):
                continue
            if s in seen:
                continue
            seen.add(s)
            declared = []
            for pat, ls in STATION_LINES:
                if re.search(pat, s, re.I):
                    declared += ls
            eco["units"].append({
                "name": s,
                "kind": ("kvk" if re.search(r"krishi vigyan|kvk", s, re.I)
                         else "station"),
                "district": place_of(s),
                "declares": sorted(set(declared)),
                "source": SITE + "DisplayDivisionPageInformation.aspx?id=" + pid,
            })

    # named centres that are not called "station" ---------------------------
    for name, short, lines in [
        ("RCRQA — Residue Control and Quality Assurance Centre", "RCRQA",
         ["food-quality"]),
        ("RTCPPPM — Pollination Centre", "RTCPPPM", ["orchard-mgmt"]),
        ("NSP — National Seed Project", "NSP", ["rootstock"]),
        ("UTP — Urban Technology Park", "UTP", []),
    ]:
        eco["units"].append({
            "name": name, "kind": "centre", "district": "Srinagar",
            "declares": lines, "short": short,
            "source": SITE + "DisplayDivisionPageInformation.aspx?id=504",
        })

    # people ----------------------------------------------------------------
    people = collections.defaultdict(lambda: {"patents": 0, "technologies": 0,
                                              "lines": collections.Counter()})
    for p in eco["patents"]:
        if p["developer"]:
            people[p["developer"]]["patents"] += 1
            if p["line"]:
                people[p["developer"]]["lines"][p["line"]] += 1
    for t in eco["technologies"]:
        if t["developer"] and not re.fullmatch(r"\d{4}", t["developer"] or ""):
            people[t["developer"]]["technologies"] += 1
            if t["line"]:
                people[t["developer"]]["lines"][t["line"]] += 1
    eco["people"] = {k: {"patents": v["patents"], "technologies": v["technologies"],
                         "lines": dict(v["lines"])}
                     for k, v in sorted(people.items())}
    return eco


def summary(eco):
    out = []
    out.append(f"patents        {len(eco['patents'])}")
    out.append(f"publications   {len(eco['publications'])}")
    out.append(f"technologies   {len(eco['technologies'])}")
    out.append(f"units          {len(eco['units'])}")
    out.append(f"named people   {len(eco['people'])}")

    unclass = sum(1 for g in ("patents", "publications", "technologies")
                  for r in eco[g] if not r["line"])
    total = sum(len(eco[g]) for g in ("patents", "publications", "technologies"))
    out.append(f"\nclassified     {total - unclass}/{total} "
               f"({unclass} left unclassified rather than forced)")

    c = collections.Counter()
    for g in ("patents", "publications", "technologies"):
        for r in eco[g]:
            if r["line"]:
                c[r["line"]] += 1
    out.append("\noutputs per research line")
    for k, n in c.most_common():
        out.append(f"  {n:>4}  {LINE_BY_KEY[k]['name']}")
    covered = set(c)
    empty = [k for k in LINE_BY_KEY if k not in covered]
    out.append(f"\nresearch lines with no output at all: {len(empty)}")
    for k in empty:
        out.append(f"        {LINE_BY_KEY[k]['name']}")
    return "\n".join(out)


if __name__ == "__main__":
    eco = extract()
    print(summary(eco))
    if "--dump" in sys.argv:
        OUT.write_text(json.dumps(eco, indent=1))
        print(f"\nwrote {OUT} ({OUT.stat().st_size:,} bytes)")
