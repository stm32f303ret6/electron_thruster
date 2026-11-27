#!/usr/bin/env bash
# Stop every orbit_sims run: rerun_queue.sh, mission_cycle/run_cases.sh and their python cases.
# Each case resumes from its results/checkpoint.pkl when its queue is started again
# (both queues pass --resume), losing at most the arc in progress.
ps -eo pid,args | awk '($2=="bash" && ($3 ~ /rerun_queue.sh$/ || $3 ~ /run_cases.sh$/)) || ($2=="xargs" && (/run_station_keeping/ || /run_case/)) {print $1}' | xargs -r kill
ps -eo pid,args | awk '$2=="python" && ($3=="run_case.py" || $3=="run_station_keeping.py") {print $1}' | xargs -r kill
echo "stopped $(date)"
