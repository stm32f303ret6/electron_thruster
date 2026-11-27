#!/usr/bin/env bash
# Box test queue (README, "Box test", 2026-11-24): the 176 mm 40 V run, its
# oscillation read-out, then the nu = 3e5 energy-corrected 14 V run.
cd "$(dirname "$0")/.."
bash run_queue.sh configs/box_40V_m25_mirror_nu1e6_R176.yaml
log=$(ls -t logs/box_40V_m25_mirror_nu1e6_R176_2026*.log 2>/dev/null | head -1)
rid=$(grep -m1 '^RUN_ID=' "$log" | cut -d= -f2)
if [ -n "$rid" ]; then
    source ~/miniforge3/etc/profile.d/conda.sh
    conda activate warpx-cpu-mpich-dev
    python osc_probe.py "outputs/$rid" > logs/box_40V_m25_mirror_nu1e6_R176_osc.log 2>&1
    echo "[queue] osc_probe rc=$? -> logs/box_40V_m25_mirror_nu1e6_R176_osc.log"
fi
bash run_queue.sh configs/coll_14V_m25_mirror_empty_8x_nu3e5_ec.yaml
echo "[queue] $(date -u +%FT%TZ) box queue all done"
