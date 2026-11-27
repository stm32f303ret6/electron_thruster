#!/usr/bin/env bash
# Collisional mass test (2026-11-22, README "Collisional mass test"): runs
# after the collision test queue (pid $1) exits.  First the energy-corrected
# 25 me run (correction check and the cohort's 25 me member), then 14 V
# (reference 400 me, then 100 me), then the 40 V pair.
# Revised 2026-11-22 20:40 UTC before any of these runs started.
while kill -0 "$1" 2>/dev/null; do sleep 30; done
cd "$(dirname "$0")/.."
exec bash run_queue.sh configs/coll_14V_m25_mirror_empty_8x_nu1e6_ec.yaml \
    configs/cmass_14V_m400_mirror_nu1e6.yaml \
    configs/cmass_14V_m100_mirror_nu1e6.yaml \
    configs/cmass_40V_m100_mirror_nu1e6.yaml \
    configs/cmass_40V_m25_mirror_nu1e6.yaml
