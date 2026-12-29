"""Seed the graph with the providers we can actually name.

Deliberately small. Everything here was read off a primary page, and every offer
records how it was derived:

  listed          the source names this unit as offering this service
  mandate-derived the source states the unit's mandate and the service follows
                  from it; nobody has published a service listing

Nothing is invented. A research station is not registered as a service provider
just because it studies the crop.

    python3 graph/seed.py              # dry run
    python3 graph/seed.py --apply
"""
import sys

import koi
import schema

SK = "https://www.skuastkashmir.ac.in/DisplayDivisionPageInformation.aspx?id=513"
SK_CENTRES = "https://www.skuastkashmir.ac.in/DisplayDivisionPageInformation.aspx?id=504"

# KVK -> district key. The university lists twelve; Malangpora is in Pulwama and
# Nyoma is in Leh district, so they share a landscape group with their district.
KVKS = {
    "KVK Srinagar":   "srinagar",
    "KVK Ganderbal":  "ganderbal",
    "KVK Malangpora": "pulwama",
    "KVK Anantnag":   "anantnag",
    "KVK Budgam":     "budgam",
    "KVK Shopian":    "shopian",
    "KVK Bandipora":  "bandipora",
    "KVK Kupwara":    "kupwara",
    "KVK Leh":        "leh",
    "KVK Kulgam":     "kulgam",
    "KVK Kargil":     "kargil",
    "KVK Nyoma":      "leh",
}

# ICAR's stated KVK mandate, quoted on the university's own page, is technology
# demonstration, on-farm testing and training. Advisory and scouting follow from
# that; anything further would be a guess.
KVK_WORKS = ["scab-advisory", "pest-scouting"]

# KOI derives the intent's entity text from the description, and entity text is
# unique per type — so a description shared verbatim across providers collides on
# the second write. Each description therefore names its own provider first.
KVK_MANDATE = (
    "ICAR Krishi Vigyan Kendra. Stated mandate on SKUAST-Kashmir's own page: to "
    "demonstrate the latest agricultural technologies to farmers and extension "
    "workers, to test and verify technologies in farmers' socio-economic conditions "
    "and identify production constraints, and to impart training by 'teaching by "
    "doing'. Financed 100% by the Government of India through ICAR."
)

# Named units with a service that is explicit in the source.
NAMED = [
    {
        "name": "RCRQA — Residual Control Centre, SKUAST-Kashmir",
        "district": "srinagar",
        "works": ["residue-testing"],
        "basis": "listed",
        "description": ("Listed as one of four named research centres of SKUAST-Kashmir, "
                        "described as the Residual Control Centre. The only pesticide "
                        "residue analysis capability identified anywhere in the J&K public "
                        "record during this build."),
        "source": SK_CENTRES,
        "contact": "",
        "confidence": 0.75,
    },
]


def intents_to_write():
    out = []
    for kvk, district in KVKS.items():
        for work in KVK_WORKS:
            out.append({
                "intentKey": f"seed:{kvk.lower().replace(' ', '-')}:{work}",
                "intentType": "OFFER",
                "publisherName": kvk,
                "landscapeGroup": district,
                "assetOffered": work,
                "description": (
                    f"{kvk}, {schema.DISTRICTS[district][0]} district — "
                    f"{schema.WORK_BY_KEY[work]['name'].lower()}. {KVK_MANDATE}"),
                # one KVK serves its own district
                "visibility": "local",
                # capture_method is CHECK-constrained to
                # manual | transcript_extraction | process_note | agent
                # (migrations/074_intent_registry.sql). The provenance distinction
                # we care about — listed vs mandate-derived — rides in tags.
                "captureMethod": "manual",
                "sourceDocument": SK,
                "sourceExcerpt": ("Krishi Vigyan Kendra ... transfer of technology from "
                                  "laboratory to farmer's field ... To impart training to "
                                  "the farmers, farmwomen, rural youth and field level "
                                  "extension functionaries."),
                "enteredBy": "graph/seed.py",
                "aiConfidence": 0.6,
                "tags": ["public-institution", "mandate-derived", "icar-kvk"],
            })
    for n in NAMED:
        for work in n["works"]:
            out.append({
                "intentKey": f"seed:{n['name'].split('—')[0].strip().lower()}:{work}",
                "intentType": "OFFER",
                "publisherName": n["name"],
                "publisherContact": n.get("contact") or None,
                "landscapeGroup": n["district"],
                "assetOffered": work,
                "description": n["description"],
                "visibility": n.get("visibility", "regional"),
                "captureMethod": "manual",
                "sourceDocument": n["source"],
                "enteredBy": "graph/seed.py",
                "aiConfidence": n["confidence"],
                "tags": ["public-institution", n["basis"]],
            })
    return out


def main():
    rows = intents_to_write()
    apply = "--apply" in sys.argv
    if not apply:
        print(f"{len(rows)} offer intents would be written\n")
        for r in rows:
            print(f"  {r['landscapeGroup']:12s} {r['assetOffered']:18s} "
                  f"{r['publisherName']:40s} [{r['captureMethod']}]")
        print("\n(dry run — pass --apply to write to KOI)")
        return

    koi.require_node()
    have = {w[0] for w in schema.WORKS}
    ok = fail = 0
    for r in rows:
        if r["assetOffered"] not in have:
            print(f"  SKIP unknown work {r['assetOffered']}")
            continue
        try:
            koi.ingest_intent(**{k: v for k, v in r.items() if v is not None})
            ok += 1
        except koi.KoiError as e:
            fail += 1
            print(f"  FAIL ingest {r['intentKey']}: {e}")
            continue
        try:
            koi.activate(r["intentKey"])
        except koi.KoiError as e:
            print(f"  WARN not activated {r['intentKey']}: {e}")
    print(f"\nwrote {ok} offer intents, {fail} failed")
    try:
        print("stats:", koi.intent_stats())
    except koi.KoiError:
        pass


if __name__ == "__main__":
    main()
