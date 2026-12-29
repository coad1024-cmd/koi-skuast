"""Route a request down the tree, and report honestly what it found.

A request is (buyer, work, district). Its key is

    domain › work › region › district

The router walks that key against what KOI holds and returns one of four
outcomes. Symbiocene's demo has two — answered, or the agent researches it.
Kashmir needs four, because the common case here is a register that publishes
how many providers exist without naming any of them:

    answered    the branch exists and names providers
    counted     published counts exist for this work and place, no names
    dead-end    a register is announced for this work and place and does not resolve
    unrecorded  nothing found at all

    python3 graph/router.py "a Shopian grower needs residue testing before export"
    python3 graph/router.py --work residue-testing --district shopian --buyer grower
"""
import json
import re
import sys

import koi
import rank
import rules
import schema

ANSWERED, COUNTED, DEAD_END, UNRECORDED = "answered", "counted", "dead-end", "unrecorded"


# --- parsing a plain-language request ---------------------------------------

_WORD = re.compile(r"[a-z]+")


def _tokens(s):
    return set(_WORD.findall(s.lower()))


def parse(text):
    """Best-effort (buyer, work, district) from a sentence. Returns what it is
    sure about and None for the rest; the caller decides what to do about gaps."""
    low = text.lower()
    toks = _tokens(low)

    district = None
    for dk, (name, _r) in schema.DISTRICTS.items():
        if name.lower() in low:
            district = dk
            break

    buyer = None
    for bk in schema.BUYERS:
        if bk in toks:
            buyer = bk
            break
    if buyer is None:
        for bk, label in schema.BUYERS.items():
            if label.lower() in low:
                buyer = bk
                break

    # score each work type by how much of its name and key the request uses
    best, best_score = None, 0.0
    for key, meta in schema.WORK_BY_KEY.items():
        name_toks = _tokens(meta["name"]) | _tokens(key.replace("-", " "))
        name_toks -= {"and", "for", "the", "of", "service", "supply", "support"}
        if not name_toks:
            continue
        hit = len(name_toks & toks)
        if not hit:
            continue
        score = hit / len(name_toks) + 0.15 * hit
        if score > best_score:
            best, best_score = key, score
    return buyer, best, district


# --- the walk ----------------------------------------------------------------

def providers(work, district):
    rows = koi.intents(status="active", intent_type="OFFER",
                       asset_offered=work, landscape_group=district, limit=100)
    if isinstance(rows, dict):
        rows = rows.get("intents", [])
    return rows or []


def route(buyer, work, district, allow_regional=True):
    key = schema.key_of(work, district)
    if key is None:
        raise ValueError(f"unknown work {work!r} or district {district!r}")
    domain, _w, region, dk = key

    found = providers(work, dk)
    scope = "district"
    if not found and allow_regional:
        # a single valley-wide lab serves every district; those are filed
        # regional rather than local
        for other in schema.DISTRICTS:
            for p in providers(work, other):
                if p.get("visibility") == "regional":
                    found.append(p)
        scope = "regional" if found else scope

    result = {
        "buyer": buyer,
        "buyer_label": schema.BUYERS.get(buyer, "a buyer"),
        "work": work,
        "work_label": schema.WORK_BY_KEY[work]["name"],
        "domain": domain,
        "domain_label": schema.DOMAINS[domain],
        "region": region,
        "region_label": schema.REGIONS[region][0],
        "district": dk,
        "district_label": schema.DISTRICTS[dk][0],
        "key": key,
        "labels": schema.labels_of(work, dk),
        "rules": rules.rules_for(work),
    }

    if found:
        result["outcome"] = ANSWERED
        result["scope"] = scope
        result["shortlist"] = rank.shortlist(found, dk)
        result["found"] = len(found)
        return result

    counted = rules.counts_for(work, dk, region)
    if counted:
        result["outcome"] = COUNTED
        result["counted"] = counted
        result["dead_ends"] = rules.dead_ends_for(work)
        return result

    de = rules.dead_ends_for(work)
    if de:
        result["outcome"] = DEAD_END
        result["dead_ends"] = de
        return result

    result["outcome"] = UNRECORDED
    return result


# --- reporting ---------------------------------------------------------------

def render(r):
    out = []
    path = " › ".join(r["labels"])
    out.append(f"{r['buyer_label']} in {r['district_label']} wants {r['work_label'].lower()}")
    out.append(f"  branch   {path}")
    out.append(f"  outcome  {r['outcome'].upper()}")

    if r["outcome"] == ANSWERED:
        out.append(f"  found    {r['found']} provider(s), matched at {r['scope']} scope")
        for i, p in enumerate(r["shortlist"], 1):
            out.append(f"   {i}. {p['name']}")
            out.append(f"      {p['why']}")
            if p.get("source"):
                out.append(f"      source: {p['source']}")
    elif r["outcome"] == COUNTED:
        c = r["counted"]
        out.append(f"  counted  {c['count']} {c['unit']} — none named publicly")
        out.append(f"           {c['detail']}")
        out.append(f"           source: {c['source']} ({c['as_of']})")
        out.append(f"           {c['source_note']}")
    elif r["outcome"] == DEAD_END:
        out.append("  no register for this work resolves:")
    else:
        out.append("  nothing found. No register, no count, no provider.")

    for url, note in r.get("dead_ends", []):
        out.append(f"   x {url}")
        out.append(f"     {note}")

    if r["rules"]:
        out.append("  rules:")
        for rl in r["rules"]:
            mark = "✓" if rl["status"] == rules.VERIFIED else "?"
            out.append(f"   {mark} [{rl['status']}] {rl['short']}")
    return "\n".join(out)


def main():
    argv = sys.argv[1:]
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]

    def opt(flag):
        if flag in argv:
            return argv[argv.index(flag) + 1]
        return None

    buyer, work, district = opt("--buyer"), opt("--work"), opt("--district")
    free = [a for a in argv if not a.startswith("--")
            and a not in (buyer, work, district)]
    if free:
        pb, pw, pd = parse(" ".join(free))
        buyer, work, district = buyer or pb, work or pw, district or pd

    if not work or not district:
        print("could not read a work type and a district from that request.")
        print(f"  work     = {work}")
        print(f"  district = {district}")
        print("\ntry: --work residue-testing --district shopian --buyer grower")
        sys.exit(2)

    koi.require_node()
    r = route(buyer or "grower", work, schema.district_key(district))
    print(json.dumps(r, indent=1, ensure_ascii=False) if as_json else render(r))


if __name__ == "__main__":
    main()
