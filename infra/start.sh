#!/usr/bin/env bash
set -euo pipefail

children=()

stop_children() {
    trap - INT TERM
    if ((${#children[@]})); then
        kill -TERM "${children[@]}" 2>/dev/null || true
        wait "${children[@]}" 2>/dev/null || true
    fi
}

trap 'stop_children; exit 0' INT TERM

alembic upgrade head
python -m deribit_tracker.entrypoints.scheduler prepare

uvicorn deribit_tracker.entrypoints.web:create_app --factory --host 127.0.0.1 --port 8000 &
children+=("$!")
python -m deribit_tracker.entrypoints.scheduler worker &
children+=("$!")
python -m deribit_tracker.entrypoints.scheduler beat &
children+=("$!")
nginx -c /etc/nginx/tracker.conf -g 'daemon off;' &
children+=("$!")

status=0
wait -n "${children[@]}" || status=$?
stop_children

if ((status == 0)); then
    status=1
fi
exit "$status"
