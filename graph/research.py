"""The SKUAST-Kashmir research ecosystem as a walkable tree.

Key:  discipline › research line › evidence kind › item

Evidence kind is deliberate. Patents and publications on the SKUAST-K site carry
a developer or an author and no division, so a tree that claimed
discipline › line › division › person would be inventing the attribution. What
the record actually supports is: here is the line, and here is every artifact on
it — patents, papers, technologies at a TRL, stations that declare it, and
sanctioned grants.

Four outcomes at a research line:

  answered  the university has output on this line
  gap       a sanctioned programme pays for it and no output exists  ← grant target
  no-funder-on-record
            output exists and no sanctioned programme we could reach names
            this line. Because HADP publishes no project list and the
            university's own registry is a stub, this means the funding record
            is silent — not that the work is unfunded.
  dark      neither output nor funding
"""
import collections
import json
import pathlib
from urllib.parse import quote

import ecosystem as eco_mod
import programmes

HERE = pathlib.Path(__file__).resolve().parent
SEED = HERE / "ecosystem_seed.json"
AFFILIATIONS_JSON = HERE / "web" / "affiliations.json"

ANSWERED = "answered"
GAP = "gap"
UNFUNDED = "no-funder-on-record"
DARK = "dark"

KINDS = {
    "patent": "Patents granted",
    "publication": "Publications",
    "technology": "Technologies at TRL",
    "station": "Stations declaring it",
    "grant": "Sanctioned grants",
    "startup": "Startups",
    "funded_project": "Funded projects",
    "staff": "Staff who name it",
    "funding_programme": "Funding programmes",
    "enterprise": "Enterprises",
    "department": "Government & allied bodies",
    "institution_group": "Institutional network",
}

STATUS_ORDER = {"Documented": 0, "Indexed": 1, "Listed": 2, "Lead": 3}

# The ecosystem axis: things that are not research output and do not sit on a
# research line, but without which the map is not the ecosystem.
SECTORS = {
    "funding": "Funding programmes",
    "market": "Markets & enterprise",
    "institutions": "Government & allied bodies",
}

_cache = {}


def _stat_mtime(path):
    try:
        return path.stat().st_mtime
    except FileNotFoundError:
        return None


def load():
    seed_mtime = _stat_mtime(SEED)
    affil_mtime = _stat_mtime(AFFILIATIONS_JSON)
    if "eco" not in _cache or _cache.get("seed_mtime") != seed_mtime:
        if SEED.exists():
            _cache["eco"] = json.loads(SEED.read_text())
        else:
            _cache["eco"] = eco_mod.extract()
        _cache["seed_mtime"] = seed_mtime
    if "affil" not in _cache or _cache.get("affil_mtime") != affil_mtime:
        if AFFILIATIONS_JSON.exists():
            _cache["affil"] = json.loads(AFFILIATIONS_JSON.read_text())
        else:
            _cache["affil"] = {"meta": {}, "organizations": []}
        _cache["affil_mtime"] = affil_mtime
    return _cache["eco"]


def load_affiliations():
    load()
    return _cache.get("affil") or {"meta": {}, "organizations": []}


def lines():
    return eco_mod.LINE_BY_KEY


def disciplines():
    return eco_mod.DISCIPLINES


def items_for(line_key):
    """Every artifact on a research line, grouped by evidence kind."""
    eco = load()
    out = collections.OrderedDict((k, []) for k in KINDS)
    for p in eco["patents"]:
        if p["line"] == line_key:
            out["patent"].append({
                "label": p["title"], "who": p["developer"],
                "detail": " · ".join(x for x in [p.get("patent_no") and
                                                 "No " + p["patent_no"],
                                                 p.get("date"), p.get("status")] if x),
                "source": p["source"]})
    for p in eco["publications"]:
        if p["line"] == line_key:
            out["publication"].append({
                "label": p["title"], "who": None,
                "detail": " · ".join(x for x in [p.get("journal"), p.get("year"),
                                                 p.get("rating") and
                                                 "rating " + p["rating"]] if x),
                "source": p["source"]})
    for t in eco["technologies"]:
        if t["line"] == line_key:
            out["technology"].append({
                "label": t["title"], "who": t["developer"],
                "detail": " · ".join(x for x in [t.get("group"),
                                                 t.get("trl") and "TRL " + t["trl"],
                                                 t.get("year")] if x),
                "source": t["source"]})
    for u in eco["units"]:
        if line_key in (u.get("declares") or []):
            out["station"].append({
                "label": u["name"], "who": None,
                "detail": " · ".join(x for x in [u.get("kind"),
                                                 u.get("district")] if x),
                "source": u["source"]})
    for sp in eco.get("startups") or []:
        if sp.get("line") == line_key:
            out["startup"].append({
                "label": sp["name"], "who": sp.get("founder"),
                "detail": " · ".join(x for x in [sp.get("sector"),
                                                 sp.get("detail")] if x)[:160],
                "source": sp.get("source")})
    for fp in eco.get("funded_projects") or []:
        if fp.get("line") == line_key:
            out["funded_project"].append({
                "label": fp["name"], "who": fp.get("pi") or fp.get("funder"),
                "detail": " · ".join(x for x in [fp.get("funder"), fp.get("amount"),
                                                 fp.get("period")] if x),
                "source": fp.get("source")})
    for st in eco.get("staff") or []:
        if st.get("line") == line_key:
            out["staff"].append({
                "label": st["name"], "who": st.get("designation"),
                "detail": " · ".join(x for x in [st.get("unit"),
                                                 st.get("specialisation")] if x),
                "source": st.get("source")})
    for fp in eco.get("funding_programmes") or []:
        if line_key in (fp.get("lines") or []):
            out["funding_programme"].append({
                "label": fp["name"], "who": fp.get("funder"),
                "detail": " · ".join(x for x in [fp.get("award_size"),
                                                 fp.get("status"),
                                                 fp.get("confidence")] if x),
                "source": fp.get("source")})
    for g in programmes.programmes_for(line_key):
        out["grant"].append({
            "label": g["name"], "who": g["owner"],
            "detail": g["scale"], "source": g["url"], "status": g["status"]})
    return out


def people_for(line_key):
    eco = load()
    out = []
    for name, rec in eco["people"].items():
        n = (rec.get("lines") or {}).get(line_key, 0)
        if n:
            out.append({"name": name, "on_line": n,
                        "patents": rec["patents"],
                        "technologies": rec["technologies"]})
    out.sort(key=lambda r: (-r["on_line"], r["name"]))
    return out


def recency(line_key):
    """Newest year on a line, from publication and technology years. Patent dates
    are d/m/Y or d-m-Y strings; we take the trailing 4-digit year when present.
    Returns (year, n_since_2020) or (None, 0) when nothing carries a date."""
    import re as _re
    eco = load()
    years = []
    for p in eco["publications"]:
        if p.get("line") == line_key and p.get("year"):
            m = _re.search(r"(19|20)\d{2}", str(p["year"]))
            if m:
                y = int(m.group(0))
                if 1950 <= y <= 2026:
                    years.append(y)
    for t in eco["technologies"]:
        if t.get("line") == line_key and t.get("year"):
            m = _re.search(r"(19|20)\d{2}", str(t["year"]))
            if m:
                years.append(int(m.group(0)))
    for pt in eco["patents"]:
        if pt.get("line") == line_key and pt.get("date"):
            m = _re.search(r"(19|20)\d{2}", str(pt["date"]))
            if m:
                years.append(int(m.group(0)))
    if not years:
        return None, 0
    return max(years), sum(1 for y in years if y >= 2020)


def outcome_for(line_key):
    its = items_for(line_key)
    supply = sum(len(its[k]) for k in ("patent", "publication", "technology",
                                       "station", "startup", "staff"))
    # a funded project recorded on the line counts as demand, not as output
    funded = bool(its["grant"]) or bool(its["funded_project"])
    if supply and funded:
        return ANSWERED, supply, funded
    if supply and not funded:
        return UNFUNDED, supply, funded
    if funded and not supply:
        return GAP, supply, funded
    return DARK, supply, funded


def build_tree(requests=None):
    """Nodes, leaves and counters for the front end."""
    requests = requests or []
    nodes = {"": {"key": "", "label": "SKUAST-K", "depth": 0, "parent": None,
                  "kind": "root"}}
    leaves = {}

    def ensure(path, label, kind, **extra):
        key = "\u203a".join(path)
        if key not in nodes:
            nodes[key] = {"key": key, "label": label, "depth": len(path),
                          "parent": "\u203a".join(path[:-1]), "kind": kind}
        nodes[key].update({k: v for k, v in extra.items() if v is not None})
        return key

    for lk, meta in lines().items():
        disc = meta["discipline"]
        its = items_for(lk)
        oc, supply, funded = outcome_for(lk)
        ensure([disc], disciplines()[disc], "discipline")
        lpath = [disc, lk]
        ensure(lpath, meta["name"], "line", outcome=oc,
               total=sum(len(v) for v in its.values()))

        for kind, label in KINDS.items():
            if not its[kind]:
                continue
            kpath = lpath + [kind]
            # annotate the branch with how much hangs off it
            ensure(kpath, f"{label} · {len(its[kind])}", "kind",
                   ekind=kind, count=len(its[kind]))
            for i, item in enumerate(its[kind]):
                ipath = kpath + [str(i)]
                key = ensure(ipath, item["label"][:70], "item",
                             ekind=kind, who=item.get("who"),
                             detail=item.get("detail"))
                leaves[key] = {
                    "key": key, "line": lk, "line_label": meta["name"],
                    "discipline": disc, "discipline_label": disciplines()[disc],
                    "evidence_kind": kind, "kind_label": label,
                    "item": item, "outcome": oc,
                }
        # a line with nothing under it is still a node on the tree — that is the
        # whole point of a gap
        if not any(its[k] for k in KINDS):
            leaves[ensure(lpath, meta["name"], "line", outcome=oc)] = {
                "key": "\u203a".join(lpath), "line": lk,
                "line_label": meta["name"], "discipline": disc,
                "discipline_label": disciplines()[disc],
                "evidence_kind": None, "kind_label": None,
                "item": None, "outcome": oc,
            }

    # --- the ecosystem axis --------------------------------------------------
    eco = load()
    affil = load_affiliations()
    aff_meta = affil.get("meta") or {}
    aff_counts = aff_meta.get("counts") or {}
    aff_orgs = affil.get("organizations") or []

    def add_sector(skey, groups, cap=None):
        """groups: {group label: [ {label, who, detail, source, ekind} ]}"""
        if not any(groups.values()):
            return
        ensure([skey], SECTORS[skey], "sector")
        for glabel, items in groups.items():
            if not items:
                continue
            gpath = [skey, glabel]
            ensure(gpath, f"{glabel} · {len(items)}", "group",
                   ekind=items[0].get("ekind"), count=len(items))
            shown = items[:cap] if (cap and len(items) > cap) else items
            for i, it in enumerate(shown):
                key = ensure(gpath + [str(i)], it["label"][:70], "item",
                             ekind=it.get("ekind"), who=it.get("who"),
                             detail=it.get("detail"))
                leaves[key] = {
                    "key": key, "sector": skey, "group": glabel,
                    "evidence_kind": it.get("ekind"), "kind_label": glabel,
                    "item": it, "outcome": it.get("outcome", "answered"),
                    "line": None,
                }
            if cap and len(items) > cap:
                ek = items[0].get("ekind")
                more_it = {
                    "label": f"… {len(items) - cap} more {glabel}",
                    "who": None, "detail": "not drawn; held in the data",
                    "source": None, "ekind": ek,
                }
                mkey = ensure(gpath + [str(cap)], more_it["label"][:70], "item",
                              ekind=ek, who=None, detail=more_it["detail"])
                leaves[mkey] = {
                    "key": mkey, "sector": skey, "group": glabel,
                    "evidence_kind": ek, "kind_label": glabel,
                    "item": more_it, "outcome": "answered", "line": None,
                }

    by_funder = {}
    for fp in eco.get("funding_programmes") or []:
        by_funder.setdefault(fp.get("funder") or "Unattributed", []).append({
            "label": fp["name"], "who": fp.get("funder"),
            "detail": " · ".join(x for x in [fp.get("award_size"),
                                             fp.get("status")] if x),
            "source": fp.get("source"), "ekind": "funding_programme",
            "outcome": "answered" if fp.get("status") == "open" else "no-funder-on-record",
        })
    add_sector("funding", by_funder, cap=25)

    by_cat = {}
    for en in eco.get("enterprises") or []:
        by_cat.setdefault(en.get("category") or "other", []).append({
            "label": en["name"], "who": en.get("district"),
            "detail": en.get("detail"), "source": en.get("source"),
            "ekind": "enterprise"})
    add_sector("market", by_cat, cap=25)

    # Preserve departments.json items under SECTORS["institutions"]
    by_type = {}
    for b in eco.get("departments") or []:
        by_type.setdefault(b.get("type") or "other", []).append({
            "label": b["name"], "who": b.get("jurisdiction"),
            "detail": b.get("role"), "source": b.get("source"),
            "ekind": "department"})
    add_sector("institutions", by_type)

    # Grouped Layer-1 summary nodes per organization type (no 1,300+ leaf explosion)
    if aff_orgs:
        ensure(["institutions"], SECTORS["institutions"], "sector")
        orgs_by_type = collections.defaultdict(list)
        for o in aff_orgs:
            orgs_by_type[o.get("type") or "Other"].append(o)
        for org_type, orgs in sorted(orgs_by_type.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            tier_counts = {s: 0 for s in ("Documented", "Indexed", "Listed", "Lead")}
            country_freq = collections.Counter()
            for o in orgs:
                bs = o.get("best_status") or "Listed"
                tier_counts[bs] = tier_counts.get(bs, 0) + 1
                for c in (o.get("countries") or []):
                    country_freq[c] += 1
            ranked_orgs = sorted(
                orgs,
                key=lambda o: (
                    STATUS_ORDER.get(o.get("best_status") or "Lead", 9),
                    -len(o.get("claims") or []),
                    (o.get("name") or "").casefold(),
                ),
            )
            sample_orgs = [
                {
                    "id": o["id"],
                    "name": o["name"],
                    "best_status": o.get("best_status"),
                    "claims_count": len(o.get("claims") or []),
                }
                for o in ranked_orgs[:8]
            ]
            ensure(
                ["institutions", f"affiliations:{org_type}"],
                f"{org_type} · {len(orgs)}",
                "group",
                ekind="institution_group",
                layer="affiliations",
                org_type=org_type,
                count=len(orgs),
                tier_counts=tier_counts,
                countries=[c for c, _ in country_freq.most_common()],
                sample_orgs=sample_orgs,
                directory_url=f"/affiliations.html?type={quote(org_type)}",
            )

    counts = collections.Counter()
    for lk in lines():
        counts[outcome_for(lk)[0]] += 1
    unclass = sum(1 for g in ("patents", "publications", "technologies")
                  for r in eco[g] if not r["line"])

    aff_orgs_count = aff_counts.get("organizations", len(aff_orgs))
    aff_claims_count = aff_counts.get("claims", sum(len(o.get("claims") or []) for o in aff_orgs))
    aff_doc_count = (aff_counts.get("by_best_status") or {}).get(
        "Documented", sum(1 for o in aff_orgs if o.get("best_status") == "Documented")
    )
    aff_countries_count = aff_counts.get(
        "countries", len({c for o in aff_orgs for c in (o.get("countries") or [])})
    )

    return {
        "nodes": list(nodes.values()),
        "leaves": leaves,
        "counters": {
            "lines": len(lines()),
            "answered": counts[ANSWERED],
            "gaps": counts[GAP],
            "unfunded": counts[UNFUNDED],
            "dark": counts[DARK],
            "patents": len(eco["patents"]),
            "publications": len(eco["publications"]),
            "people": len(eco["people"]),
            "units": len(eco["units"]),
            "unclassified": unclass,
            "funding_programmes": len(eco.get("funding_programmes") or []),
            "enterprises": len(eco.get("enterprises") or []),
            "departments": len(eco.get("departments") or []),
            "affiliations": aff_orgs_count or len(eco.get("affiliations") or []),
            "affiliations_orgs": aff_orgs_count,
            "affiliations_claims": aff_claims_count,
            "affiliations_documented": aff_doc_count,
            "affiliations_countries": aff_countries_count,
            "requests": len(requests),
        },
        "requests": requests[-60:],
    }


def _institutional_connections_for(line_key, line_meta):
    eco = load()
    affil = load_affiliations()
    orgs = affil.get("organizations") or []

    unit_names = {
        u["name"].strip().lower()
        for u in (eco.get("units") or [])
        if line_key in (u.get("declares") or []) and u.get("name")
    }
    funded_titles = {
        fp["name"].strip().lower()
        for fp in (eco.get("funded_projects") or [])
        if fp.get("line") == line_key and fp.get("name")
    }

    matched = []
    domain_freq = collections.Counter()
    for org in orgs:
        l2 = org.get("layer2") or {}
        hooks = l2.get("ecosystem_hooks") or {}
        rlines = hooks.get("research_lines") or []
        sub_units = [su["name"] for su in (l2.get("sub_units") or []) if isinstance(su, dict) and su.get("name")]
        instruments = [ins["title"] for ins in (l2.get("instruments") or []) if isinstance(ins, dict) and ins.get("title")]

        unit_hit = any(su.lower() in unit_names for su in sub_units)
        inst_hit = any(it.lower() in funded_titles for it in instruments)
        line_hit = line_key in rlines
        if not (line_hit or unit_hit or inst_hit):
            continue

        for d in (hooks.get("domains") or []):
            domain_freq[d] += 1

        # Rank narrower/documented matches ahead of broad domain-only matches
        specificity = 0 if (unit_hit or inst_hit or any("sponsored project" in (c.get("relationship") or "").lower() for c in (org.get("claims") or []))) else 1
        rank = (
            specificity,
            STATUS_ORDER.get(org.get("best_status") or "Lead", 9),
            -len(org.get("claims") or []),
            (org.get("name") or "").casefold(),
        )
        relationships = sorted({c.get("relationship") for c in (org.get("claims") or []) if c.get("relationship")})
        matched.append((rank, {
            "id": org["id"],
            "name": org["name"],
            "type": org.get("type"),
            "best_status": org.get("best_status"),
            "relationships": relationships[:5],
            "sub_units": sub_units[:5],
            "instruments": instruments[:5],
            "lifecycle_status": (l2.get("lifecycle") or {}).get("primary_status") or "unknown",
            "directory_url": f"/affiliations.html?q={quote(org.get('name') or '')}",
        }))

    matched.sort(key=lambda pair: pair[0])
    items = [item for _, item in matched[:25]]
    if domain_freq:
        top_domain = domain_freq.most_common(1)[0][0]
        dir_url = f"/affiliations.html?domain={quote(top_domain)}"
    else:
        dir_url = f"/affiliations.html?q={quote(line_meta['name'])}"
    return {
        "total": len(matched),
        "items": items,
        "directory_url": dir_url,
    }


def line_detail(line_key):
    """Everything the graph holds about one research line."""
    meta = lines()[line_key]
    its = items_for(line_key)
    oc, supply, funded = outcome_for(line_key)
    latest, since2020 = recency(line_key)
    return {
        "line": line_key, "name": meta["name"],
        "latest_year": latest, "outputs_since_2020": since2020,
        "discipline": meta["discipline"],
        "discipline_label": disciplines()[meta["discipline"]],
        "outcome": oc, "supply": supply,
        "counts": {k: len(v) for k, v in its.items()},
        "items": its,
        "people": people_for(line_key),
        "programmes": programmes.programmes_for(line_key),
        "unfunded_note": programmes.UNFUNDED.get(line_key),
        "demand_dead_ends": programmes.DEMAND_DEAD_ENDS,
        "institutional_connections": _institutional_connections_for(line_key, meta),
    }


def parse(text):
    """Pick the research line a question is about, by token overlap."""
    t = (text or "").lower()
    best, score = None, 0
    for lk, meta in lines().items():
        s = 0
        if meta["re"].search(t):
            s += 3
        for word in meta["name"].lower().replace("&", " ").split():
            if len(word) > 3 and word in t:
                s += 1
        if s > score:
            best, score = lk, s
    return best


def route(question):
    lk = parse(question)
    if not lk:
        return {"outcome": "unparsed", "question": question,
                "note": "No research line in the schema matches that question. "
                        "The graph does not guess."}
    d = line_detail(lk)
    d["question"] = question
    d["key"] = [d["discipline"], lk]
    d["labels"] = [d["discipline_label"], d["name"]]
    return d


def render(d):
    if d["outcome"] == "unparsed":
        return f"? {d['question']}\n  {d['note']}"
    out = [f"  {' › '.join(d['labels'])}",
           f"  outcome   {d['outcome'].upper()}",
           f"  output    {d['supply']} artifact(s): " +
           ", ".join(f"{v} {KINDS[k].lower()}" for k, v in d["counts"].items() if v)
           or "  output    none"]
    if d["people"]:
        out.append("  named     " + ", ".join(p["name"] for p in d["people"][:6]))
    if d["programmes"]:
        for g in d["programmes"]:
            out.append(f"  funded by {g['name']} — {g['status']}")
    else:
        out.append("  funded by no sanctioned programme on record")
    if d.get("unfunded_note"):
        out.append(f"  cost      {d['unfunded_note']}")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(render(route(" ".join(sys.argv[1:]))))
    else:
        t = build_tree()
        print(json.dumps(t["counters"], indent=1))
        for lk in lines():
            oc, s, f = outcome_for(lk)
            if oc in (GAP, DARK):
                print(f"  {oc:<9} {lines()[lk]['name']}")
