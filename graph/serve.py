"""Local server for the SKUAST-K research ecosystem graph.

    ./venv/bin/python3 graph/serve.py        # then open http://127.0.0.1:8353
"""
import pathlib
import threading
import time

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import ecosystem as eco_mod
import programmes
import research

HERE = pathlib.Path(__file__).resolve().parent
WEB = HERE / "web"

app = FastAPI(title="SKUAST-K research ecosystem")

REQUESTS = []
_lock = threading.Lock()


@app.get("/api/schema")
def api_schema():
    return {
        "disciplines": research.disciplines(),
        "lines": [{"key": k, "name": v["name"], "discipline": v["discipline"]}
                  for k, v in research.lines().items()],
        "kinds": research.KINDS,
        "programmes": {k: {"name": v["name"], "owner": v["owner"],
                           "scale": v["scale"], "status": v["status"],
                           "note": v.get("note"), "url": v["url"]}
                       for k, v in programmes.PROGRAMMES.items()},
        "demand_dead_ends": programmes.DEMAND_DEAD_ENDS,
    }


@app.get("/api/tree")
def api_tree():
    with _lock:
        reqs = list(REQUESTS)
    return research.build_tree(reqs)


@app.get("/api/affiliations/summary")
def api_affiliations_summary():
    affil = research.load_affiliations()
    meta = dict(affil.get("meta") or {})
    counts = meta.get("counts") or {}
    meta["by_type"] = counts.get("by_type") or {}
    meta["by_best_status"] = counts.get("by_best_status") or {}
    meta["by_status"] = counts.get("by_status") or {}
    return meta


@app.get("/api/line/{key}")
def api_line(key: str):
    if key not in research.lines():
        return JSONResponse({"error": "no such research line"}, status_code=404)
    return research.line_detail(key)


class Ask(BaseModel):
    question: str


@app.post("/api/ask")
def api_ask(a: Ask):
    d = research.route(a.question)
    rec = {"at": time.time(), "question": a.question,
           "outcome": d["outcome"],
           "line": d.get("line"), "labels": d.get("labels", [])}
    with _lock:
        REQUESTS.append(rec)
    d["request"] = rec
    return d


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


app.mount("/", StaticFiles(directory=WEB), name="web")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8353, log_level="warning")
