#!/usr/bin/env bash
# Trapping test (2026-11-22, README "Trapping test"): runs after the start-up
# test queue (pid $1) exits.
while kill -0 "$1" 2>/dev/null; do sleep 30; done
cd "$(dirname "$0")/.."
exec bash run_queue.sh configs/trap_14V_m25_mirror_empty_8x.yaml \
    configs/trap_14V_m25_mirror_bulk_8x.yaml \
    configs/trap_14V_m25_mirror_empty_8x_ppc8.yaml
