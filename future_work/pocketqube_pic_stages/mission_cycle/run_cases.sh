#!/usr/bin/env bash
# Run every mission_cycle case, JOBS at a time (default 6; ~0.3 GB RAM and one core each,
# ~40 min per 12-year case, less for those that re-enter).  Logs: logs/<case>.log.
# Usage: bash run_cases.sh [JOBS] [case ...]
cd "$(dirname "$0")"
source ~/miniforge3/etc/profile.d/conda.sh
conda activate tudat-sk
JOBS=${1:-6}; shift || true
mkdir -p logs
if [ $# -gt 0 ]; then printf '%s\n' "$@"; else ls cases; fi |
  xargs -P "$JOBS" -I{} bash -c 't=$(date +%s); nice -n 5 python run_case.py {} --resume >> logs/{}.log 2>&1; echo "{} rc=$? $(( $(date +%s) - t )) s"'
echo "ALL DONE $(date -u +%FT%TZ)"
