"""Fold the crawler outputs in graph/data/ into the ecosystem seed.

Each input is optional. A file that is missing, empty or malformed is reported
and skipped — it never silently degrades the seed, and it never invents a
replacement.

    ./venv/bin/python3 graph/merge.py            # report what would change
    ./venv/bin/python3 graph/merge.py --apply    # rewrite ecosystem_seed.json
"""
import json
import pathlib
import re
import sys
from urllib.parse import quote

import ecosystem as eco_mod

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data"
SEED = HERE / "ecosystem_seed.json"
AFFILIATIONS_JSON = HERE / "web" / "affiliations.json"

SOURCES = {
    "publications": DATA / "publications_full.json",
    "startups": DATA / "startups.json",
    "faculty": DATA / "faculty_divisions.json",
    "collaborations": DATA / "collaborations.json",
    "startups_enriched": DATA / "startups_enriched.json",
    "staff_rosters": DATA / "staff_rosters.json",
    "funding_programmes": DATA / "funding_programmes.json",
    "enterprises": DATA / "enterprises.json",
    "departments": DATA / "departments.json",
}


def _load(path):
    if not path.exists():
        return None, "missing"
    try:
        txt = path.read_text().strip()
        if not txt:
            return None, "empty"
        return json.loads(txt), "ok"
    except json.JSONDecodeError as e:
        return None, f"malformed JSON: {e}"


def _clean(s):
    return (s or "").strip()


# Page chrome leaks into a PDF roster when the footer sits inside the table the
# parser found. Two such rows appeared ("HOW TO REACH QUICK USEFUL LINKS CONTACT
# US ..."). Reject anything that reads as navigation rather than a person.
_NAV = re.compile(r"QUICK USEFUL|CONTACT US|HOW TO REACH|USEFUL LINKS|"
                  r"ACCESS|NEWS OR|COPYRIGHT|ALL RIGHTS", re.I)


def _name_key(name):
    """Normalised key for matching one person across sources. 'Dr.Feroz Ahmad
    Shah' and 'Dr. Feroz Ahmad Shah' are one person; the site writes both."""
    n = re.sub(r"^(dr|prof|mr|ms|mrs|er|sh|shri|miss)\.?\s*", "",
               (name or "").strip(), flags=re.I)
    n = re.sub(r"[^a-z]+", " ", n.lower()).strip()
    return n


def _looks_like_a_person(name):
    if len(name) > 70 or _NAV.search(name):
        return False
    # a real name carries lower-case letters; the nav rows are shouted
    return any(c.islower() for c in name)


def merge():
    eco = eco_mod.extract()
    report = []

    # --- publications: replace page 1 with the full set ---------------------
    doc, st = _load(SOURCES["publications"])
    if st != "ok":
        report.append(f"publications      {st} — keeping the {len(eco['publications'])} already held")
    else:
        rows = doc.get("publications") or []
        expected = doc.get("expected_total")
        if not rows:
            report.append("publications      file holds no rows — keeping existing")
        else:
            new = []
            seen = set()
            for r in rows:
                title = _clean(r.get("title"))
                if not title:
                    continue
                k = title.lower()
                if k in seen:
                    continue
                seen.add(k)
                new.append({
                    "title": title,
                    "journal": _clean(r.get("journal")) or None,
                    "year": _clean(r.get("year")) or None,
                    "rating": _clean(r.get("rating")) or None,
                    "line": eco_mod.classify(title),
                    "source": doc.get("source")
                              or "https://skuastkashmir.ac.in/PublicationDisplay.aspx",
                })
            before = len(eco["publications"])
            eco["publications"] = new
            note = ""
            if expected and len(rows) != expected:
                note = f" (file says expected {expected}, held {len(rows)})"
            report.append(f"publications      {before} -> {len(new)} unique"
                          f" from {len(rows)} rows{note}")

    # --- startups -----------------------------------------------------------
    doc, st = _load(SOURCES["startups"])
    eco["startups"] = []
    if st != "ok":
        report.append(f"startups          {st}")
    elif not doc.get("found"):
        checked = len(doc.get("pages_checked") or [])
        report.append(f"startups          none published; {checked} URL(s) checked and recorded")
        eco["startups_dead_ends"] = doc.get("pages_checked") or []
    else:
        for s in doc.get("startups") or []:
            name = _clean(s.get("name"))
            if not name:
                continue
            eco["startups"].append({
                "name": name,
                "founder": _clean(s.get("founder")) or None,
                "sector": _clean(s.get("sector")) or None,
                "detail": _clean(s.get("detail")) or None,
                "line": eco_mod.classify(name + " " + _clean(s.get("sector"))
                                         + " " + _clean(s.get("detail"))),
                "source": s.get("source"),
            })
        eco["incubation"] = doc.get("incubation") or []
        report.append(f"startups          {len(eco['startups'])} named, "
                      f"{len(eco.get('incubation') or [])} incubation record(s)")

    # --- faculties, divisions, academic staff --------------------------------
    doc, st = _load(SOURCES["faculty"])
    eco["faculties"], eco["divisions"], eco["staff"] = [], [], []
    if st != "ok":
        report.append(f"faculty/divisions {st}")
    else:
        for f in doc.get("faculties") or []:
            if _clean(f.get("name")):
                eco["faculties"].append({"name": _clean(f["name"]),
                                         "id": f.get("id"),
                                         "source": f.get("url")})
        for d in doc.get("divisions") or []:
            if _clean(d.get("name")):
                eco["divisions"].append({"name": _clean(d["name"]),
                                         "id": d.get("id"),
                                         "source": d.get("url")})
        for p in doc.get("people") or []:
            name = _clean(p.get("name"))
            if not name:
                continue
            spec = _clean(p.get("specialisation"))
            eco["staff"].append({
                "name": name,
                "designation": _clean(p.get("designation")) or None,
                "specialisation": spec or None,
                "unit": _clean(p.get("unit")) or None,
                "line": eco_mod.classify(spec) if spec else None,
                "source": p.get("source"),
            })
        report.append(f"faculty/divisions {len(eco['faculties'])} faculties, "
                      f"{len(eco['divisions'])} divisions, {len(eco['staff'])} staff")

    # --- collaborations, funded projects, schemes ----------------------------
    doc, st = _load(SOURCES["collaborations"])
    eco["collaborations"], eco["funded_projects"], eco["schemes"] = [], [], []
    if st != "ok":
        report.append(f"collaborations    {st}")
    else:
        eco["collaborations"] = [c for c in (doc.get("collaborations") or [])
                                 if _clean(c.get("partner"))]
        for fp in doc.get("funded_projects") or []:
            name = _clean(fp.get("name"))
            if not name:
                continue
            eco["funded_projects"].append({
                "name": name, "funder": _clean(fp.get("funder")) or None,
                "amount": _clean(fp.get("amount")) or None,
                "period": _clean(fp.get("period")) or None,
                "pi": _clean(fp.get("pi")) or None,
                "line": eco_mod.classify(name),
                "source": fp.get("source"),
            })
        eco["schemes"] = doc.get("schemes") or []
        report.append(f"collaborations    {len(eco['collaborations'])} partners, "
                      f"{len(eco['funded_projects'])} funded projects, "
                      f"{len(eco['schemes'])} scheme heading(s)")

    # --- enriched posters: founders, divisions, funding ----------------------
    doc, st = _load(SOURCES["startups_enriched"])
    eco["startup_funding"] = []
    if st != "ok":
        report.append(f"startups_enriched {st}")
    else:
        by_name = {s["name"]: s for s in eco["startups"]}
        founders = divisions_named = 0
        for s in doc.get("startups") or []:
            fl = s.get("founders") or []
            founders += len(fl)
            divisions_named += sum(1 for f in fl if f.get("division"))
            tgt = by_name.get(_clean(s.get("name")))
            if tgt is not None:
                tgt["founders"] = fl
                tgt["label_used"] = s.get("label_used")
                tgt["co_innovators"] = s.get("co_innovators") or []
                tgt["external_incubator"] = s.get("external_incubator") or []
            for f in s.get("funding") or []:
                eco["startup_funding"].append({
                    "funder": _clean(f.get("funder")) or None,
                    "award": _clean(f.get("award")) or None,
                    "amount": _clean(f.get("amount")) or None,
                    "year": _clean(f.get("year")) or None,
                    # the printed sentence is kept so an amount can always be
                    # checked against what the poster actually says
                    "verbatim": f.get("verbatim"),
                    "notes": f.get("notes"),
                    "startup": _clean(s.get("name")),
                    "poster": s.get("poster"),
                })
            # a founder with a division is a person->division link, which the
            # patent and publication tables never carry
            for f in fl:
                if _clean(f.get("name")):
                    eco["staff"].append({
                        "name": _clean(f["name"]),
                        "designation": _clean(f.get("designation")) or None,
                        "specialisation": None,
                        "unit": _clean(f.get("division")) or _clean(f.get("faculty")) or None,
                        "line": eco_mod.classify(_clean(s.get("name"))),
                        "source": s.get("source"),
                    })
        amounts = sum(1 for f in eco["startup_funding"] if f["amount"])
        report.append(f"startups_enriched {founders} founders "
                      f"({divisions_named} with a division), "
                      f"{len(eco['startup_funding'])} funding/award records, "
                      f"{amounts} carrying a figure")

    # --- staff rosters from the division PDFs --------------------------------
    doc, st = _load(SOURCES["staff_rosters"])
    if st != "ok":
        report.append(f"staff_rosters     {st}")
    else:
        added = dropped = 0
        for p in doc.get("people") or []:
            name = _clean(p.get("name"))
            if not name or not _looks_like_a_person(name):
                dropped += 1
                continue
            spec = _clean(p.get("specialisation"))
            eco["staff"].append({
                "name": name,
                "designation": _clean(p.get("designation")) or None,
                "specialisation": spec or None,
                "unit": _clean(p.get("division")) or None,
                "line": eco_mod.classify(spec) if spec else None,
                "ocr": bool(p.get("ocr")),
                "source": p.get("source"),
            })
            added += 1
        ocr = sum(1 for p in doc.get("people") or [] if p.get("ocr"))
        report.append(f"staff_rosters     {added} staff from "
                      f"{len(doc.get('pdfs') or [])} PDF(s), {ocr} via OCR")

    # --- the ecosystem around the university ---------------------------------
    # These are not research outputs and do not sit on a research line. They form
    # a second axis of the map: money available, the commercial chain, and the
    # institutions that govern it.
    doc, st = _load(SOURCES["funding_programmes"])
    eco["funding_programmes"] = []
    if st != "ok":
        report.append(f"funding programmes {st}")
    else:
        for g in doc.get("programmes") or []:
            name = _clean(g.get("name"))
            if not name:
                continue
            eco["funding_programmes"].append({
                "name": name, "funder": _clean(g.get("funder")) or None,
                "what_it_funds": _clean(g.get("what_it_funds")) or None,
                "eligibility": _clean(g.get("eligibility")) or None,
                "award_size": _clean(g.get("award_size")) or None,
                "duration": _clean(g.get("duration")) or None,
                "status": _clean(g.get("status")) or "unknown",
                "lines": g.get("lines") or [],
                "confidence": _clean(g.get("confidence")) or "unverified",
                "note": g.get("note"), "source": g.get("url"),
            })
        openn = sum(1 for g in eco["funding_programmes"] if g["status"] == "open")
        ver = sum(1 for g in eco["funding_programmes"] if g["confidence"] == "verified")
        eco["funding_not_found"] = doc.get("not_found") or []
        report.append(f"funding programmes {len(eco['funding_programmes'])} "
                      f"({ver} verified, {openn} open)")

    doc, st = _load(SOURCES["enterprises"])
    eco["enterprises"], eco["enterprise_counts"] = [], []
    if st != "ok":
        report.append(f"enterprises       {st}")
    else:
        for c in doc.get("categories") or []:
            cat = _clean(c.get("category")) or "other"
            eco["enterprise_counts"].append({
                "category": cat, "count": c.get("count"),
                "count_detail": c.get("count_detail"), "as_of": c.get("as_of"),
                "named": len(c.get("named_entities") or []),
                "confidence": c.get("confidence"), "note": c.get("note"),
                "source": c.get("source"),
            })
            for ent in c.get("named_entities") or []:
                if _clean(ent.get("name")):
                    eco["enterprises"].append({
                        "name": _clean(ent["name"]), "category": cat,
                        "district": _clean(ent.get("district")) or None,
                        "detail": _clean(ent.get("detail")) or None,
                        "source": ent.get("source"),
                    })
        eco["enterprise_conflicts"] = doc.get("conflicts") or []
        report.append(f"enterprises       {len(eco['enterprises'])} named across "
                      f"{len(eco['enterprise_counts'])} categor(ies), "
                      f"{len(eco['enterprise_conflicts'])} conflict(s)")

    doc, st = _load(SOURCES["departments"])
    eco["departments"] = []
    if st != "ok":
        report.append(f"departments       {st}")
    else:
        for b in doc.get("bodies") or []:
            name = _clean(b.get("name"))
            if not name:
                continue
            eco["departments"].append({
                "name": name, "type": _clean(b.get("type")) or "other",
                "role": _clean(b.get("role")) or None,
                "jurisdiction": _clean(b.get("jurisdiction")) or None,
                "relation_to_skuast": b.get("relation_to_skuast"),
                "confidence": _clean(b.get("confidence")) or "unverified",
                "source": b.get("url"),
            })
        ver = sum(1 for b in eco["departments"] if b["confidence"] == "verified")
        linked = sum(1 for b in eco["departments"] if b["relation_to_skuast"])
        report.append(f"departments       {len(eco['departments'])} bodies "
                      f"({ver} verified, {linked} linked to SKUAST)")

    # --- the affiliation network --------------------------------------------
    # graph/data/affiliations/*.json: partner institutions evidenced from
    # OpenAlex co-authorship records, the university's own ranking-submission
    # annexures, and the PSA RuTAG report. Aggregated by institution, because
    # one node per co-authored paper would swamp the graph.
    adir = DATA / "affiliations"
    eco["affiliations"] = []
    if not adir.is_dir():
        report.append("affiliations      missing")
    else:
        agg, files, bad = {}, 0, []
        for f in sorted(adir.glob("*.json")):
            doc, st = _load(f)
            if st != "ok" or not isinstance(doc, list):
                bad.append(f"{f.name}: {st}")
                continue
            files += 1
            for r in doc:
                name = _clean(r.get("name"))
                if not name:
                    continue
                k = name.lower()
                cur = agg.setdefault(k, {
                    "name": name, "type": _clean(r.get("type")) or "other",
                    "relationships": set(), "records": 0,
                    "country": _clean(r.get("country")) or None,
                    "layer": f.stem, "source": r.get("url"),
                    "locator": r.get("locator"),
                })
                cur["records"] += 1
                rel = _clean(r.get("relationship"))
                if rel:
                    cur["relationships"].add(rel)
                if not cur["country"] and r.get("country"):
                    cur["country"] = _clean(r["country"])
        for v in agg.values():
            v["relationships"] = sorted(v["relationships"])
            eco["affiliations"].append(v)
        eco["affiliations"].sort(key=lambda r: (-r["records"], r["name"]))
        coauth = sum(1 for a in eco["affiliations"]
                     if any("author" in r.lower() for r in a["relationships"]))
        mou = sum(1 for a in eco["affiliations"]
                  if any("mou" in r.lower() for r in a["relationships"]))
        report.append(f"affiliations      {len(eco['affiliations'])} institutions "
                      f"from {files} file(s) — {coauth} via co-authorship, "
                      f"{mou} via MoU" + (f"; skipped {bad}" if bad else ""))

    # --- Layer-1 <-> Layer-2 institutional cross-links (from affiliations.json) ---
    aff_doc, aff_st = _load(AFFILIATIONS_JSON)
    if aff_st != "ok" or not isinstance(aff_doc, dict) or not isinstance(aff_doc.get("organizations"), list):
        report.append(f"institutional_links {aff_st} — skipping Layer-1/2 cross-links")
    else:
        meta = aff_doc.get("meta") or {}
        counts = meta.get("counts") or {}
        orgs = aff_doc.get("organizations") or []
        eco["affiliations_summary"] = {
            "organizations": counts.get("organizations", len(orgs)),
            "claims": counts.get("claims", sum(len(o.get("claims") or []) for o in orgs)),
            "countries": counts.get("countries", len({c for o in orgs for c in (o.get("countries") or [])})),
            "by_type": counts.get("by_type") or {},
            "by_best_status": counts.get("by_best_status") or {},
            "layer2_counts": counts.get("layer2") or {},
        }
        links = []
        for org in orgs:
            l2 = org.get("layer2") or {}
            hooks = l2.get("ecosystem_hooks") or {}
            sub_units = [su.get("name") for su in (l2.get("sub_units") or []) if isinstance(su, dict) and su.get("name")]
            instruments = [ins.get("title") for ins in (l2.get("instruments") or []) if isinstance(ins, dict) and ins.get("title")]
            domains = hooks.get("domains") or []
            works = hooks.get("works") or []
            districts = hooks.get("districts") or []
            research_lines = hooks.get("research_lines") or []
            claims = org.get("claims") or []
            has_mou_or_funded = any(
                any(kw in (c.get("relationship") or "").lower() for kw in ("mou", "sponsored project", "funded", "agreement"))
                for c in claims
            )
            if not (domains or works or districts or research_lines or sub_units or instruments or has_mou_or_funded):
                continue
            lc = l2.get("lifecycle") or {}
            links.append({
                "org_id": org.get("id"),
                "name": org.get("name"),
                "type": org.get("type"),
                "best_status": org.get("best_status"),
                "countries": org.get("countries") or [],
                "sub_units": sub_units,
                "domains": domains,
                "works": works,
                "districts": districts,
                "research_lines": research_lines,
                "instruments": instruments,
                "lifecycle_status": lc.get("primary_status") or "unknown",
                "directory_url": f"/affiliations.html?q={quote(org.get('name') or '')}",
            })
        eco["institutional_links"] = links
        report.append(f"institutional_links {len(links)} Layer-1/2 linked institutions from affiliations.json")

    # --- de-duplicate staff across sources -----------------------------------
    # The same scientist can appear in a division's inline HTML table, in its
    # roster PDF and on a startup poster. Keep the richest record per person and
    # remember every source it came from.
    merged = {}
    for rec in eco["staff"]:
        k = _name_key(rec["name"])
        if not k:
            continue
        cur = merged.get(k)
        if cur is None:
            rec["sources"] = [rec.get("source")] if rec.get("source") else []
            merged[k] = rec
            continue
        for field in ("designation", "specialisation", "unit", "line"):
            if not cur.get(field) and rec.get(field):
                cur[field] = rec[field]
        if rec.get("source") and rec["source"] not in cur["sources"]:
            cur["sources"].append(rec["source"])
    dupes = len(eco["staff"]) - len(merged)
    eco["staff"] = sorted(merged.values(), key=lambda r: r["name"])
    report.append(f"staff de-duplicated {dupes} duplicate row(s) folded; "
                  f"{len(eco['staff'])} distinct people")

    # --- people index rebuilt over everything --------------------------------
    # patents and technologies already produced eco["people"]; add staff whose
    # specialisation names a line, without clobbering patent counts
    for s in eco["staff"]:
        rec = eco["people"].setdefault(s["name"], {"patents": 0, "technologies": 0,
                                                   "lines": {}})
        rec.setdefault("designation", s.get("designation"))
        rec.setdefault("unit", s.get("unit"))
        if s["line"]:
            rec["lines"][s["line"]] = rec["lines"].get(s["line"], 0) + 1

    unclass = sum(1 for g in ("patents", "publications", "technologies")
                  for r in eco[g] if not r.get("line"))
    total = sum(len(eco[g]) for g in ("patents", "publications", "technologies"))
    report.append(f"\nclassified        {total - unclass}/{total} outputs "
                  f"({unclass} left unclassified)")
    report.append(f"people            {len(eco['people'])} named")
    return eco, report


if __name__ == "__main__":
    eco, report = merge()
    print("\n".join(report))
    if "--apply" in sys.argv:
        SEED.write_text(json.dumps(eco, indent=1))
        print(f"\nwrote {SEED} ({SEED.stat().st_size:,} bytes)")
    else:
        print("\n(dry run — pass --apply to write ecosystem_seed.json)")
