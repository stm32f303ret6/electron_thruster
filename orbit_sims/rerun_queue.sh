#!/usr/bin/env bash
# Run the cases listed (one per non-comment line) in rerun_pending.txt, JOBS at a time
# (default 6), in conda env tudat-sk. Logs: rerun_logs/<case>.log; one line per finished case
# ("<case> rc=<code> <seconds> s") on stdout. Usage: bash rerun_queue.sh [JOBS]
cd "$(dirname "$0")"
source ~/miniforge3/etc/profile.d/conda.sh
conda activate tudat-sk
JOBS=${1:-6}
mkdir -p rerun_logs
grep -v '^#' rerun_pending.txt | grep -v '^$' |
  xargs -P "$JOBS" -I{} bash -c 't=$(date +%s); nice -n 5 python run_station_keeping.py {} --resume >> rerun_logs/{}.log 2>&1; echo "{} rc=$? $(( $(date +%s) - t )) s"'
echo "ALL DONE $(date -u +%FT%TZ)"
