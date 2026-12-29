"""The research agent: when the graph misses, go and read the public record.

On a miss the agent takes the reading list for that work, fetches each source
through a real browser (several J&K sites refuse plain clients), hands the text
to KOI for entity extraction, and registers whatever organisations come back as
offer intents on that branch.

It records the attempt either way. "The agent read three registers and none of
them names a provider" is a finding, and the graph keeps it rather than looking
as though nobody asked.

    ./venv/bin/python3 graph/agent.py --work nursery-plants --district kulgam
    ./venv/bin/python3 graph/agent.py --replay-last
"""
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys

import koi
import schema
import store

HERE = pathlib.Path(__file__).resolve().parent
CACHE = HERE / "cache"
LOG = HERE / "agent-log.jsonl"
CACHE.mkdir(exist_ok=True)

# What to read for each kind of work. Status of each was established by hand and
# is recorded in sources.md; the agent re-checks rather than trusting that file.
READING_LIST = {
    "nursery-plants": [
        ("https://hortikashmir.jk.gov.in/NurseryRegistration.html",
         "Directorate of Horticulture Kashmir, nursery registration"),
        ("https://nnp.nhb.gov.in/Directory/NurseryDirectory?page=1",
         "NHB National Nursery Portal directory"),
    ],
    "rootstock-supply": [
        ("https://hortikashmir.jk.gov.in/NurseryRegistration.html",
         "Directorate of Horticulture Kashmir, nursery registration"),
    ],
    "ca-storage": [
        ("https://hadp.jk.gov.in/", "HADP programme portal"),
    ],
    "cold-storage": [
        ("https://hadp.jk.gov.in/", "HADP programme portal"),
    ],
    "residue-testing": [
        ("https://www.skuastkashmir.ac.in/DisplayDivisionPageInformation.aspx?id=504",
         "SKUAST-Kashmir research centres"),
    ],
    "fpo-formation": [
        ("https://jkcip.jk.gov.in/about/", "JKCIP programme description"),
    ],
    "subsidy-application": [
        ("https://hadp.jk.gov.in/", "HADP programme portal"),
        ("https://dakshkisan.jk.gov.in", "Daksh Kisan skilling portal"),
    ],
}

# Words that mark a line as naming an organisation rather than prose. This is a
# tripwire only: it tells us whether a page looks like it contains provider names,
# and its output is reported but never written to the graph. It cannot tell a firm
# from a course title — an early run had it register "Enterprises Established",
# a counter label off the HADP homepage, as a provider.
ORG_HINT = re.compile(
    r"\b(nursery|nurseries|pvt|private limited|ltd|agro|horticulture|cold storage|"
    r"store|packhouse|pack house|enterprises|industries|farms?|society|"
    r"co-?operative|association|company|traders|exports?)\b", re.I)

# The demand side, not the supply side. A ministry that funds the work is not a
# firm that sells it, and must never land on a branch as a provider.
NOT_A_PROVIDER = re.compile(
    r"\b(department|government|ministry|directorate|council|mission|programme|"
    r"program|scheme|authority|commission|secretariat|informatics|nic|"
    r"administration|committee|union territory|govt)\b", re.I)


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def fetch(url, timeout_ms=60000):
    """Fetch through a real browser. Returns (ok, text, note)."""
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    dest = CACHE / f"{key}.html"
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False, "", "playwright is not installed in this interpreter"
    # The venv's playwright wants a browser build that is not downloaded, and
    # pulling another ~150 MB of chromium is not worth it when the system has
    # one. CHROMIUM_PATH overrides if ever needed.
    import os
    exe = os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium-browser")
    launch = {"args": ["--no-sandbox"]}
    if os.path.exists(exe):
        launch["executable_path"] = exe
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(**launch)
            ctx = b.new_context(viewport={"width": 1400, "height": 1100},
                                ignore_https_errors=True)
            pg = ctx.new_page()
            r = pg.goto(url, wait_until="networkidle", timeout=timeout_ms)
            pg.wait_for_timeout(1500)
            html = pg.content()
            status = r.status if r else 0
            b.close()
    except Exception as e:
        return False, "", f"{type(e).__name__}: {str(e)[:160]}"
    if status >= 400:
        return False, "", f"HTTP {status}"
    dest.write_text(html, encoding="utf-8")
    text = re.sub(r"<script.*?</script>", "", html, flags=re.S)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return True, text.strip(), f"HTTP {status}, {len(html)} bytes"


def ingest(url, label, text):
    """Hand the page to KOI so its own extractor runs over it."""
    key = hashlib.sha256(url.encode()).hexdigest()[:12]
    path = CACHE / f"agent-{key}.md"
    path.write_text(f"# {label}\n\nSource: {url}\nRead: {_now()}\n\n{text[:120000]}\n",
                    encoding="utf-8")
    try:
        return koi.post("/documents/ingest", {
            "source_path": str(path),
            "tier": "standard",
            "slug": f"agent-{key}",
            "name": label,
            "source_url": url,
            "retrieval_method": "playwright",
            "force": True,
        })
    except koi.KoiError as e:
        return {"error": str(e)[:300]}


def candidates(text, limit=40):
    """Lines that look like they name an organisation. Deliberately crude: KOI's
    own extractor is the real reader, this is only a tripwire that tells us
    whether a page contains provider names at all."""
    out = []
    for line in (l.strip() for l in text.splitlines()):
        if not (4 < len(line) < 120):
            continue
        if not ORG_HINT.search(line):
            continue
        if line.lower().startswith(("the ", "a ", "this ", "it ", "we ")):
            continue
        if sum(c.isdigit() for c in line) > len(line) / 3:
            continue
        out.append(line)
        if len(out) >= limit:
            break
    return out


def register(name, work, district, url, excerpt):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower())[:60].strip("-")
    key = f"agent:{slug}:{work}:{district}"
    koi.ingest_intent(
        intentKey=key, intentType="OFFER", publisherName=name[:200],
        landscapeGroup=district, assetOffered=work, visibility="local",
        description=f"{name} — {schema.WORK_BY_KEY[work]['name'].lower()}, "
                    f"{schema.DISTRICTS[district][0]}. Extracted by the research "
                    f"agent from {url}.",
        captureMethod="agent", sourceDocument=url, sourceExcerpt=excerpt[:500],
        enteredBy="graph/agent.py", aiConfidence=0.35,
        tags=["agent-extracted", "unconfirmed"])
    koi.activate(key, reviewed_by="graph/agent.py")
    return key


def research(work, district, write=True):
    koi.require_node()
    district = schema.district_key(district)
    if work not in schema.WORK_BY_KEY:
        raise ValueError(f"unknown work {work!r}")
    plan = READING_LIST.get(work, [])
    run = {"at": _now(), "work": work, "district": district,
           "sources": [], "registered": [], "outcome": None}

    if not plan:
        run["outcome"] = "no-reading-list"
        _log(run)
        return run

    for url, label in plan:
        ok, text, note = fetch(url)
        rec = {"url": url, "label": label, "ok": ok, "note": note,
               "candidates": [], "ingested": False}
        if ok:
            rec["candidates"] = candidates(text)[:12]   # reported, never written
            ing = ingest(url, label, text)
            rec["ingested"] = "error" not in ing
            if ing.get("error"):
                rec["ingest_error"] = ing["error"]

            # Only what KOI's own extractor typed as an Organization, minus the
            # bodies that fund or regulate the work rather than sell it.
            orgs = store.entities_for_document(url)
            kept, dropped = [], []
            for o in orgs:
                name = (o.get("entity_text") or "").strip()
                if not name or len(name) > 160:
                    continue
                (dropped if NOT_A_PROVIDER.search(name) else kept).append(name)
            rec["extracted"] = kept
            rec["excluded_as_demand_side"] = dropped
            if write:
                for name in kept:
                    try:
                        rec.setdefault("written", []).append(
                            register(name, work, district, url, name))
                        run["registered"].append(name)
                    except koi.KoiError as e:
                        rec.setdefault("write_errors", []).append(str(e)[:160])
        run["sources"].append(rec)

    reachable = [s for s in run["sources"] if s["ok"]]
    if run["registered"]:
        run["outcome"] = "branch-written"
    elif not reachable:
        run["outcome"] = "all-sources-unreachable"
    else:
        run["outcome"] = "read-but-no-providers-named"
    _log(run)
    return run


def _log(run):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(run, ensure_ascii=False) + "\n")


def last_run():
    if not LOG.exists():
        return None
    lines = [l for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    return json.loads(lines[-1]) if lines else None


def render(run):
    if not run:
        return "no agent runs recorded"
    out = [f"agent run {run['at']}",
           f"  work      {run['work']}",
           f"  district  {run['district']}",
           f"  outcome   {run['outcome'].upper()}"]
    for s in run["sources"]:
        mark = "ok " if s["ok"] else "x  "
        out.append(f"  {mark}{s['url']}")
        out.append(f"      {s['label']} — {s['note']}")
        if s["ok"]:
            out.append(f"      ingested into KOI: {s['ingested']}")
            ex = s.get("extracted") or []
            dr = s.get("excluded_as_demand_side") or []
            if ex:
                out.append(f"      organisations extracted by KOI: {len(ex)}")
                for c in ex[:6]:
                    out.append(f"        + {c[:90]}")
            else:
                out.append("      KOI extracted no organisation that sells this work")
            if dr:
                out.append(f"      excluded as demand side: {', '.join(dr[:4])[:120]}")
            if s.get("candidates"):
                out.append(f"      (regex tripwire saw {len(s['candidates'])} org-shaped lines; not written)")
    if run["registered"]:
        out.append(f"  wrote {len(run['registered'])} provider(s) onto the branch")
    return "\n".join(out)


def main():
    argv = sys.argv[1:]
    if "--replay-last" in argv:
        print(render(last_run()))
        return

    def opt(f, d=None):
        return argv[argv.index(f) + 1] if f in argv else d

    work, district = opt("--work"), opt("--district")
    if not work or not district:
        sys.exit("usage: agent.py --work <work-key> --district <district> [--dry-run]")
    run = research(work, district, write="--dry-run" not in argv)
    print(render(run))


if __name__ == "__main__":
    main()
