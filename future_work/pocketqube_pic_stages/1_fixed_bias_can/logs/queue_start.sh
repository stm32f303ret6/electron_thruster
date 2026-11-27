#!/usr/bin/env bash
# Start-up test (2026-11-22, README "Start-up test"): once the running
# mass_14V_m100 (pid $1) exits, analyze it, then run the two empty-start
# configs.  Replaces the rest of the step-1 queue (m400 and the 40 V pair)
# and the step 2-4 queues, which wait on this test's verdict.
while kill -0 "$1" 2>/dev/null; do sleep 30; done
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
set -u
RID=20261121T234212Z_mass_14V_m100_bcc6ada8
echo "[queue-start] $(date -u +%FT%TZ) mass_14V_m100 exited; analyzing $RID"
python analyze.py --run "outputs/$RID" > logs/mass_14V_m100_analysis.log 2>&1
echo "[queue-start] analysis rc=$? -> logs/mass_14V_m100_analysis.log"
exec bash run_queue.sh configs/start_14V_m25_mirror_empty.yaml \
    configs/start_14V_m100_mirror_empty.yaml
