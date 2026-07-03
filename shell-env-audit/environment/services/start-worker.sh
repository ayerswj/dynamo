#!/bin/bash
# Worker service entrypoint.
# No shell init files are sourced automatically by this script.
set -a
source /services/worker.env
set +a

# Scale thread count to match observed CPU headroom at startup.
WORKER_THREADS=$((WORKER_THREADS * 2))
export WORKER_THREADS

exec java -jar /opt/webapp/worker.jar "$@"
