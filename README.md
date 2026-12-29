# KOI node for SKUAST-K research

Local KOI node (code: ../koi-processor-node, unmodified) holding public SKUAST-K documents. Research use only, not advice for growers.

    ./node.sh start | stop | status
    venv/bin/python ask.py "What can I spray at green tip stage?"
    venv/bin/python eval.py                 # scored retrieval test

- `koi.env` holds local passwords and tokens: do not share or commit it.
- Everything listens on 127.0.0.1 only. Most KOI routes have no login: do not expose port 8351.
- Search embeddings are local (Ollama nomic-embed-text through `embed_shim.py`). Re-embed before sharing an index with a node that uses OpenAI.
- Fact extraction (`--tier standard`) sends the document text to Claude through your Claude Code login. Use `--tier rag` for anything confidential.
- `spray_schedule.py` holds the spray table and checks each dose against the PDF. A plant pathologist has not reviewed it.
- `link_entities.py` merges duplicate names from a reviewed list.

## Add a document

    set -a; . ./koi.env; set +a; cd ../koi-processor-node
    ../koi-skuast/venv/bin/python scripts/ingest_document.py --source-path FILE.md --tier rag \
      --slug SHORT-NAME --name "Title" --source-url URL --group-id skuast-context

## Evidence base (docs/evidence/)

Sourced inputs for a spray-timing model, each note naming its source and evidence tier.
Papers downloaded to `papers/`. `state/identity-decisions.md` records every by-hand identity decision
KOI required; `state/alias-decisions.json` and `state/type-decisions.json` are read by the extractor
through DOC_IDENTITY_ALIAS_DECISIONS and DOC_IDENTITY_TYPE_DECISIONS.

Measured retrieval (eval3.py, 22 questions): right source document 20/22 in the top result;
the exact answer text in the top 5 results only 15/22. Every failure is a table row lookup, so
table values are answered by exact lookup in `ask.py`, not by search.
