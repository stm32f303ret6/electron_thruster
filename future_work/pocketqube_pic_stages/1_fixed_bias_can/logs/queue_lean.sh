#!/usr/bin/env bash
# Lean-plan queue (README, "Lean plan", pre-registered 2026-11-24 19:00 UTC).
# Runs 1-4 in order; run 5 (40 V 100 me) only if the fill test's near-probe
# onset is <= 7.0 us (H_fill), the rule written before the run.
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
probe () {   # $1 = config name: osc_probe on its newest run
    local log rid
    log=$(ls -t logs/"$1"_2026*.log 2>/dev/null | head -1)
    rid=$(grep -m1 '^RUN_ID=' "$log" | cut -d= -f2)
    [ -n "$rid" ] || return 1
    python osc_probe.py "outputs/$rid" > "logs/$1_osc.log" 2>&1
    echo "[queue] osc_probe rc=$? -> logs/$1_osc.log"
}
bash run_queue.sh configs/fill_40V_m25_mirror_nu1e6_bulk.yaml
probe fill_40V_m25_mirror_nu1e6_bulk
t_on=$(sed -n 's/^ONSET_near t_on = \([0-9.]*\) us$/\1/p' logs/fill_40V_m25_mirror_nu1e6_bulk_osc.log)
if [ -n "$t_on" ] && awk -v t="$t_on" 'BEGIN{exit !(t <= 7.0)}'; then
    verdict="run"; why="H_fill: near-probe onset ${t_on} us <= 7.0"
elif [ -n "$t_on" ] && awk -v t="$t_on" 'BEGIN{exit !(t < 8.5)}'; then
    verdict="hold"; why="inconclusive: near-probe onset ${t_on} us in (7.0, 8.5)"
else
    verdict="hold"; why="H_box: near-probe onset ${t_on:-none} (>= 8.5 us or none)"
fi
{ echo "$verdict"; echo "# $(date -u +%FT%TZ) fill test: $why (README, \"Lean plan\")"; } > logs/decision_40V_m100_lean.txt
echo "[queue] $(date -u +%FT%TZ) fill-test decision: $verdict ($why)"
bash run_queue.sh configs/num_14V_m25_mirror_nu1e6_ec_cell1mm.yaml configs/num_40V_m25_mirror_nu1e6_cell1mm.yaml
probe num_40V_m25_mirror_nu1e6_cell1mm
bash run_queue.sh configs/curve_4p4V_m25_mirror_nu1e6.yaml
if [ "$(head -1 logs/decision_40V_m100_lean.txt)" = "run" ]; then
    bash run_queue.sh configs/cmass_40V_m100_mirror_nu1e6.yaml
    probe cmass_40V_m100_mirror_nu1e6
else
    echo "[queue] $(date -u +%FT%TZ) cmass_40V_m100 held by the fill-test rule"
fi
echo "[queue] $(date -u +%FT%TZ) lean queue all done"
