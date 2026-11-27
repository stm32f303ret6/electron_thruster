#!/usr/bin/env bash
# Collision test (2026-11-22, README "Collision test"): runs after the
# trapping test queue (pid $1) exits.
while kill -0 "$1" 2>/dev/null; do sleep 30; done
cd "$(dirname "$0")/.."
exec bash run_queue.sh configs/coll_14V_m25_mirror_empty_8x_nu1e6.yaml \
    configs/coll_14V_m25_mirror_empty_8x_nu3e5.yaml
