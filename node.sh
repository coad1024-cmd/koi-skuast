#!/usr/bin/env bash
# Usage: ./node.sh start|stop|status
W="$(cd "$(dirname "$0")" && pwd)"; R="$W/../koi-processor-node"; PY="$W/venv/bin/python"
set -a; . "$W/koi.env"; set +a
up() { curl -s -o /dev/null -m 3 "$1"; }
case "$1" in
 start)
  "$W/pg/bin/pg_ctl" -D "$W/pgdata" status >/dev/null || "$W/pg/bin/pg_ctl" -D "$W/pgdata" -l "$W/logs/pg.log" -w start >/dev/null
  up localhost:8352/docs || { cd "$W"; setsid nohup "$PY" -m uvicorn embed_shim:app --host 127.0.0.1 --port 8352 >logs/shim.log 2>&1 & echo $! >"$W/state/shim.pid"; }
  up localhost:8351/health || { cd "$R"; setsid nohup "$PY" -m uvicorn api.personal_ingest_api:app --host 127.0.0.1 --port 8351 >"$W/logs/api.log" 2>&1 & echo $! >"$W/state/api.pid"; }
  for _ in $(seq 40); do up localhost:8351/health && break; sleep 1; done; curl -s localhost:8351/health; echo;;
 stop) for p in api shim; do kill "$(cat "$W/state/$p.pid")" 2>/dev/null; done; "$W/pg/bin/pg_ctl" -D "$W/pgdata" -m fast stop;;
 status) "$W/pg/bin/pg_ctl" -D "$W/pgdata" status | head -1; curl -s localhost:8351/health; echo;;
esac
