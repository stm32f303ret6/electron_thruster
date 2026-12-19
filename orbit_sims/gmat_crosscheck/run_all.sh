#!/usr/bin/env bash
# Generate and run the GMAT cross-check for the 2019 and 2024 held orbits and the free falls of one geometry.
#   GMAT_BIN=~/opt/gmat/GMAT/R2026a/bin ./run_all.sh [geometry]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
GEOM="${1:-slender_can}"
GMAT_BIN="${GMAT_BIN:-$HOME/opt/gmat/GMAT/R2026a/bin}"
PY="${PY:-$HOME/miniforge3/envs/tudat-sk/bin/python}"
JOBS="${JOBS:-$(nproc)}"

cases=$(cd "$HERE/../validation_cases" && ls -d held/*_2019/ held/*_2024/ "$GEOM"/*/ | sed 's:/$::')
"$PY" "$HERE/make_gmat_scripts.py" $cases > /dev/null

cd "$GMAT_BIN"   # GMAT resolves its data paths relative to bin/
printf '%s\n' $cases | xargs -P "$JOBS" -I{} sh -c '
  d="'"$HERE"'/results/{}"
  start=$(date +%s)
  if ./GmatConsole --run "$d/case.script" --logfile "$d/gmat.log" > "$d/console.txt" 2>&1; then
    echo "{} ok $(( $(date +%s) - start )) s"
  else
    echo "{} FAILED (see $d/console.txt)"
  fi'
