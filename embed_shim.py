"""OpenAI-compatible /v1/embeddings served from local Ollama (nomic-embed-text, 768-d).

KOI's ingest hard-codes OpenAI 3072-d vectors. Zero-padding 768 -> 3072 leaves cosine
similarity unchanged, so KOI's schema works as is and no text leaves this machine.
Vectors made here are NOT comparable with real OpenAI vectors: re-embed before sharing
an index with a node that uses OpenAI.
"""
import httpx
from fastapi import FastAPI, Request

app = FastAPI()
MODEL = "nomic-embed-text"
client = httpx.AsyncClient(base_url="http://127.0.0.1:11434", timeout=300)


@app.post("/v1/embeddings")
async def embeddings(req: Request):
    body = await req.json()
    texts = body["input"] if isinstance(body["input"], list) else [body["input"]]
    dim = body.get("dimensions") or 3072
    r = await client.post("/api/embed", json={
        "model": MODEL, "input": texts, "truncate": True, "options": {"num_ctx": 8192}})
    r.raise_for_status()
    j = r.json()
    n = j.get("prompt_eval_count", 0)
    return {"object": "list", "model": MODEL, "usage": {"prompt_tokens": n, "total_tokens": n},
            "data": [{"object": "embedding", "index": i, "embedding": v + [0.0] * (dim - len(v))}
                     for i, v in enumerate(j["embeddings"])]}
