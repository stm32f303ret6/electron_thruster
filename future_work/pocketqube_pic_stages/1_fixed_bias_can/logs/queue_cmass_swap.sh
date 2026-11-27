#!/usr/bin/env bash
# Collisional mass test, reordered (2026-11-23 04:30 UTC, README "Collisional
# mass test", amendment of that time; before any cohort member was read).
# $1 = pid of the running 14 V 400 me simulation, left behind when the old
# queue (queue_cmass.sh, pid 223037) was stopped.  Then: its analysis, 14 V
# 100 me, 40 V 25 me, the 40 V 100 me run only if the pre-registered rule
# says so, and last the corrected nu = 3e5 rerun.
while kill -0 "$1" 2>/dev/null; do sleep 30; done
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
log400=$(ls -t logs/cmass_14V_m400_mirror_nu1e6_2026*.log | head -1)
rid=$(grep -m1 '^RUN_ID=' "$log400" | cut -d= -f2)
echo "[queue] $(date -u +%FT%TZ) end configs/cmass_14V_m400_mirror_nu1e6.yaml rc=n/a(orphaned) run=$rid"
if [ -n "$rid" ]; then
    python analyze.py --run "outputs/$rid" > logs/cmass_14V_m400_mirror_nu1e6_analysis.log 2>&1
    echo "[queue] analysis rc=$? -> logs/cmass_14V_m400_mirror_nu1e6_analysis.log"
fi
bash run_queue.sh configs/cmass_14V_m100_mirror_nu1e6.yaml configs/cmass_40V_m25_mirror_nu1e6.yaml
# Rule: run 40 V 100 me unless logs/decision_40V_m100.txt says "skip" AND the
# 40 V 25 me run passed its ion-Boltzmann gate.  Missing file -> run.
a40=logs/cmass_40V_m25_mirror_nu1e6_analysis.log
if grep -qx skip logs/decision_40V_m100.txt 2>/dev/null && [ -f "$a40" ] \
   && grep -q '^\[PASS\] ions_boltzmann' "$a40"; then
    echo "[queue] $(date -u +%FT%TZ) skip configs/cmass_40V_m100_mirror_nu1e6.yaml (rule: no hint at 14 V, 40 V ions Boltzmann)"
    bash run_queue.sh configs/coll_14V_m25_mirror_empty_8x_nu3e5_ec.yaml
else
    echo "[queue] $(date -u +%FT%TZ) run configs/cmass_40V_m100_mirror_nu1e6.yaml (rule)"
    bash run_queue.sh configs/cmass_40V_m100_mirror_nu1e6.yaml configs/coll_14V_m25_mirror_empty_8x_nu3e5_ec.yaml
fi
echo "[queue] $(date -u +%FT%TZ) swap queue all done"
