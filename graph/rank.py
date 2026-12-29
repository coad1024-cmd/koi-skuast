"""Rank the providers on a branch.

Symbiocene scores firms on past work, place, price and results, and labels the
whole shortlist ILLUSTRATIVE because the data behind those axes does not exist
yet. We keep the same four axes and do the opposite with the gaps: an axis with
no evidence renders as the words "no evidence", never as a number. A score is
only ever built from axes that are actually populated, and every provider says
which ones those were.

Axes:
  past_work  claims and attestations in KOI for this provider
  place      same district, or regional cover
  price      a published rate
  results    a measured outcome on record
"""
import koi
import store

NO_EVIDENCE = "no evidence"


def _past_work(intent):
    """Attested work on record. KOI's /claims/ layer is where this would come
    from; nothing in the J&K public record has produced a claim yet, so this is
    honestly empty rather than fabricated."""
    try:
        rid = intent.get("intent_rid") or intent.get("intentRid")
        if not rid:
            return None
        rows = koi.get("/claims/", limit=5, subject=rid)
        n = len(rows if isinstance(rows, list) else rows.get("claims", []))
        return n or None
    except Exception:
        return None


def _place(intent, district):
    if intent.get("landscape_group") == district:
        return "in district"
    if intent.get("visibility") == "regional":
        return "regional cover"
    return None


def _price(intent):
    q = (intent.get("quantity") or "").strip()
    return q or None


def _results(intent):
    # A measured outcome would arrive as an attestation on a claim. None exist.
    return None


def score(intent, district):
    axes = {
        "past work": _past_work(intent),
        "place": _place(intent, district),
        "price": _price(intent),
        "results": _results(intent),
    }
    populated = {k: v for k, v in axes.items() if v}
    # confidence the source gave us, used only to order within the same evidence tier
    conf = intent.get("ai_confidence")
    conf = float(conf) if conf is not None else 0.0
    return len(populated), conf, axes, populated


def why(axes, populated, intent):
    bits = []
    for name in ("past work", "place", "price", "results"):
        v = axes.get(name)
        bits.append(f"{name}: {v}" if v else f"{name}: {NO_EVIDENCE}")
    basis = [t for t in (intent.get("tags") or []) if t in
             ("listed", "mandate-derived", "agent-extracted")]
    if basis:
        bits.append("basis: " + ", ".join(basis))
    return " · ".join(bits)


def shortlist(intents, district, limit=7):
    prov = store.provenance([it.get("intent_key") for it in intents])
    scored = []
    for it in intents:
        p = prov.get(it.get("intent_key") or "", {})
        it = dict(it)
        it.setdefault("source_document", p.get("source_document"))
        it.setdefault("ai_confidence", p.get("ai_confidence"))
        n, conf, axes, populated = score(it, district)
        scored.append({
            "name": it.get("publisher_name") or it.get("publisherName") or "unnamed",
            "contact": it.get("publisher_contact") or "",
            "axes": axes,
            "populated": sorted(populated),
            "evidence_axes": n,
            "confidence": conf,
            "why": why(axes, populated, it),
            "source": it.get("source_document") or "",
            "intent_key": it.get("intent_key") or "",
        })
    scored.sort(key=lambda p: (-p["evidence_axes"], -p["confidence"], p["name"]))
    return scored[:limit]
