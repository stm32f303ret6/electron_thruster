#!/usr/bin/env bash
# Run scenario configs one at a time (one WarpX process per GPU: concurrent
# contexts on one consumer GPU ran ~17x slower per step in the 2026-11-21
# pilot), then analyze each COMPLETE run.  Launch detached:
#
#   setsid nohup bash run_queue.sh configs/a.yaml configs/b.yaml \
#       > logs/queue_<date>.log 2>&1 < /dev/null &
cd "$(dirname "$0")"
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev   # conda activate scripts are not nounset-safe
set -u
mkdir -p logs
for cfg in "$@"; do
    name=$(basename "$cfg" .yaml)
    log="logs/${name}_$(date -u +%Y%m%dT%H%M%SZ).log"
    echo "[queue] $(date -u +%FT%TZ) start $cfg -> $log"
    python simulation.py --config "$cfg" > "$log" 2>&1
    rc=$?
    rid=$(grep -m1 '^RUN_ID=' "$log" | cut -d= -f2)
    echo "[queue] $(date -u +%FT%TZ) end $cfg rc=$rc run=$rid"
    if [ "$rc" -eq 0 ] && [ -n "$rid" ]; then
        python analyze.py --run "outputs/$rid" > "logs/${name}_analysis.log" 2>&1
        echo "[queue] analysis rc=$? -> logs/${name}_analysis.log"
    fi
done
echo "[queue] $(date -u +%FT%TZ) all done"
