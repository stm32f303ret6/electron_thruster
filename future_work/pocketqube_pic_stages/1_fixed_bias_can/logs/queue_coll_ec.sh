#!/usr/bin/env bash
# Corrected collision-test rerun (2026-11-23, README "Collisional mass test",
# amendment of 02:00 UTC): runs after the collisional mass queue (pid $1)
# exits, so it delays no mass result.  Can be dropped any time before it starts.
while kill -0 "$1" 2>/dev/null; do sleep 30; done
cd "$(dirname "$0")/.."
exec bash run_queue.sh configs/coll_14V_m25_mirror_empty_8x_nu3e5_ec.yaml
