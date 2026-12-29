"""Thin client for the local KOI node.

Everything in graph/ talks to KOI through here so the base URL, timeouts and
error reporting live in one place. The node is local-only (127.0.0.1) and needs
no auth for the endpoints we use.
"""
import os
import sys

import httpx

BASE = os.environ.get("KOI_BASE", "http://127.0.0.1:8351")
TIMEOUT = float(os.environ.get("KOI_TIMEOUT", "90"))


def _token():
    """/documents/ingest validates a *session* token against the session_tokens
    table — the claims service token is rejected there. A long-lived local token
    for this graph lives in koi.env (mode 0600) as KOI_GRAPH_SESSION_TOKEN.
    Never print it."""
    tok = os.environ.get("KOI_GRAPH_SESSION_TOKEN")
    if tok:
        return tok
    import pathlib
    import re as _re
    env = pathlib.Path(__file__).resolve().parent.parent / "koi.env"
    if env.exists():
        for line in env.read_text().splitlines():
            m = _re.match(r"^KOI_GRAPH_SESSION_TOKEN=(.+)$", line.strip())
            if m:
                return m.group(1).strip().strip('"').strip("'")
    return None


def _headers():
    tok = _token()
    return {"Authorization": f"Bearer {tok}"} if tok else {}


class KoiError(RuntimeError):
    pass


def _check(r, what):
    if r.status_code >= 400:
        raise KoiError(f"{what} -> HTTP {r.status_code}: {r.text[:400]}")
    return r


def get(path, **params):
    r = httpx.get(BASE + path, params=params or None, timeout=TIMEOUT,
                  headers=_headers())
    return _check(r, f"GET {path}").json()


def post(path, payload=None, **params):
    r = httpx.post(BASE + path, json=payload, params=params or None,
                   timeout=TIMEOUT, headers=_headers())
    return _check(r, f"POST {path}").json()


def patch(path, payload=None, **params):
    r = httpx.patch(BASE + path, json=payload, params=params or None,
                    timeout=TIMEOUT, headers=_headers())
    return _check(r, f"PATCH {path}").json()


def health():
    return get("/health")


def alive():
    """True when the node answers at all. /health's embedding_available reads a
    state file written by an embedding-repair daemon we do not run, so it fails
    closed and is not a usable liveness signal. Embedding capability is checked
    separately with /diagnostics/embedding-preflight."""
    try:
        return health().get("status") == "healthy"
    except Exception:
        return False


def embedding_ok():
    try:
        pre = get("/diagnostics/embedding-preflight")
        return bool(pre.get("dimension_check", {}).get("pass"))
    except Exception:
        return False


def require_node():
    if not alive():
        sys.exit(f"KOI node is not answering on {BASE}. Run ./node.sh start first.")


# --- intents: the request-routing layer -------------------------------------

def vocabulary():
    return get("/intents/vocabulary")


def add_vocabulary(asset_key, display_name, category=None, landscape_group=None):
    return post("/intents/vocabulary", {
        "assetKey": asset_key, "displayName": display_name,
        "category": category, "landscapeGroup": landscape_group,
    })


def groups():
    return get("/intents/groups")


def add_group(group_key, display_name, coordinator_name=None, coordinator_contact=None):
    return post("/intents/groups", {
        "groupKey": group_key, "displayName": display_name,
        "coordinatorName": coordinator_name, "coordinatorContact": coordinator_contact,
    })


def ingest_intent(**kw):
    """kw maps to IntentIngestRequest. Required: intentKey, intentType,
    publisherName, landscapeGroup."""
    return post("/intents/ingest", kw)


def activate(intent_key, reviewed_by="graph/seed.py"):
    """Intents land as 'draft'. Matching only considers 'active', and KOI refuses a
    direct draft->active PATCH: promotion goes through the review endpoint, which
    records who did it."""
    return post(f"/intents/{intent_key}/review", {"reviewedBy": reviewed_by})


def match(landscape_group=None, include_regional=True):
    return post("/intents/match", {
        "landscapeGroup": landscape_group, "includeRegional": include_regional,
    })


def digest(landscape_group):
    return get(f"/intents/digest/{landscape_group}")


def intents(**params):
    """GET /intents/ returns the discovery view, which carries no publisher name.
    /intents/detail carries it, so the graph reads details.

    Upstream bug, found 2026-12-26 against this node: /intents/detail accepts
    asset_offered and asset_wanted and then ignores them — the discovery view
    honours the same parameters correctly. Filtering those two client-side until
    that is fixed, so a query for residue testing cannot come back holding
    scab advisory.
    """
    want_offered = params.pop("asset_offered", None)
    want_wanted = params.pop("asset_wanted", None)
    rows = get("/intents/detail", **params)
    if isinstance(rows, dict):
        rows = rows.get("intents", [])
    rows = rows or []
    if want_offered is not None:
        rows = [r for r in rows if r.get("asset_offered") == want_offered]
    if want_wanted is not None:
        rows = [r for r in rows if r.get("asset_wanted") == want_wanted]
    return rows


def intent_stats():
    return get("/intents/stats")


# --- knowledge ---------------------------------------------------------------

def unified_search(query, limit=25, include="memories,facts"):
    return get("/knowledge/unified-search", query=query, include=include, limit=limit)


def entity_search(query, limit=20):
    return get("/entity-search", query=query, limit=limit)


def sql(statement):
    return post("/sql", {"query": statement})
