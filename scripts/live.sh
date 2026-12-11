#!/usr/bin/env bash
set -euo pipefail

PORT="${LIVE_SERVER_PORT:-7413}"
HOST="${LIVE_SERVER_HOST:-0.0.0.0}"
LOG="/tmp/docket-liveserver.log"
PIDFILE="/tmp/docket-liveserver.pid"

cd "$(dirname "$0")/.."

DB="${DOCKET_DB:-$PWD/data/docket.db}"
DEV_ROOT="${DOCKET_DEV_ROOT:-$HOME/dev}"

if lsof -i ":$PORT" -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "Port $PORT already has a listener. Stop it or set LIVE_SERVER_PORT." >&2
    exit 1
fi

nohup env PORT="$PORT" HOST="$HOST" DOCKET_DB="$DB" DOCKET_DEV_ROOT="$DEV_ROOT" \
    PYTHONUNBUFFERED=1 python3 -m app >"$LOG" 2>&1 &
PID=$!
echo "$PID" >"$PIDFILE"

ready=false
for _ in $(seq 1 30); do
    if ! kill -0 "$PID" 2>/dev/null; then
        break
    fi
    if curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1; then
        ready=true
        break
    fi
    sleep 0.5
done

if [[ "$ready" != true ]]; then
    kill "$PID" 2>/dev/null || true
    rm -f "$PIDFILE"
    echo "Docket did not become healthy on port $PORT. Last 20 log lines:" >&2
    tail -n 20 "$LOG" >&2
    exit 1
fi

echo "Docket live on $HOST:$PORT"
echo "URL: http://127.0.0.1:$PORT"
echo "Log: $LOG"
echo "PID: $PID"
echo "Stop: kill \$(cat $PIDFILE)"
