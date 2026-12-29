"""Read-only access to the provenance columns KOI stores but does not serve.

`/intents/detail` returns publisher name, tags and description, but not
`source_document` or `source_excerpt` — and a provider without a resolvable
source is exactly what this graph refuses to show. So those two columns are read
straight from the node's own Postgres, read-only, and nothing here ever writes.

Run graph scripts with the node's venv, which has psycopg2:
    ./venv/bin/python3 graph/router.py ...
"""
import os
import pathlib
import re

_ENV = pathlib.Path(__file__).resolve().parent.parent / "koi.env"
_URL = None


def _url():
    global _URL
    if _URL:
        return _URL
    url = os.environ.get("POSTGRES_URL")
    if not url and _ENV.exists():
        for line in _ENV.read_text().splitlines():
            m = re.match(r"^POSTGRES_URL=(.+)$", line.strip())
            if m:
                url = m.group(1).strip().strip('"').strip("'")
                break
    _URL = url
    return url


def entities_for_document(source_url, types=("Organization",)):
    """Entities KOI's own extractor linked to a document it ingested.

    This is what the research agent registers from. A regular expression over the
    page text is only a tripwire — it cannot tell a firm from a course title, and
    writing its output to the graph would put invented providers on a branch."""
    url = _url()
    if not url or not source_url:
        return []
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        return []
    try:
        with psycopg2.connect(url) as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    "select e.entity_text, e.entity_type, l.mention_count, l.context "
                    "from document_entity_links l "
                    "join entity_registry e on e.fuseki_uri = l.entity_uri "
                    "where l.document_rid in ("
                    "  select document_rid from document_ingestion_log "
                    "  where source_url = %s) "
                    "and e.entity_type = any(%s) "
                    "order by l.mention_count desc nulls last",
                    (source_url, list(types)))
                return [dict(r) for r in cur.fetchall()]
    except Exception:
        return []


def provenance(intent_keys):
    """intent_key -> {source_document, source_excerpt, ai_confidence}."""
    keys = [k for k in intent_keys if k]
    if not keys:
        return {}
    url = _url()
    if not url:
        return {}
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        return {}
    try:
        with psycopg2.connect(url) as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    "select intent_key, source_document, source_excerpt, ai_confidence "
                    "from intent_registry where intent_key = any(%s)", (keys,))
                return {r["intent_key"]: dict(r) for r in cur.fetchall()}
    except Exception:
        # the graph degrades to "source unavailable" rather than failing
        return {}
