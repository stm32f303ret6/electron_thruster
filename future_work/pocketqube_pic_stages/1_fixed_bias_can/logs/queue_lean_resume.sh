#!/usr/bin/env bash
# Lean-plan queue, resumed after the 2026-11-24 21:25 UTC pause: runs 2-5.
# Run 1 (fill test) is done: its onset was read from the partial run
# (README, "Fill test read"), and logs/decision_40V_m100_lean.txt says "run".
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
probe () { local log rid; log=$(ls -t logs/"$1"_2026*.log 2>/dev/null | head -1)
    rid=$(grep -m1 '^RUN_ID=' "$log" | cut -d= -f2); [ -n "$rid" ] || return 1
    python osc_probe.py "outputs/$rid" > "logs/$1_osc.log" 2>&1
    echo "[queue] osc_probe rc=$? -> logs/$1_osc.log"; }
bash run_queue.sh configs/num_14V_m25_mirror_nu1e6_ec_cell1mm.yaml configs/num_40V_m25_mirror_nu1e6_cell1mm.yaml
probe num_40V_m25_mirror_nu1e6_cell1mm
bash run_queue.sh configs/curve_4p4V_m25_mirror_nu1e6.yaml
if [ "$(head -1 logs/decision_40V_m100_lean.txt)" = "run" ]; then
    bash run_queue.sh configs/cmass_40V_m100_mirror_nu1e6.yaml; probe cmass_40V_m100_mirror_nu1e6
else echo "[queue] $(date -u +%FT%TZ) cmass_40V_m100 held by the fill-test rule"; fi
echo "[queue] $(date -u +%FT%TZ) lean queue all done"
