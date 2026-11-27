#!/usr/bin/env bash
# When the mission_cycle queue prints ALL DONE and no run_case.py is left, give its cores to the
# orbit re-run: GNU xargs runs one more job at a time per SIGUSR1 (8 -> 14).
M=../future_work/pocketqube_pic_stages/mission_cycle/logs_run_cases.out
cd "$(dirname "$0")"
until grep -q "ALL DONE" "$M" 2>/dev/null && ! ps -eo args | awk '$1=="python" && $2=="run_case.py" {f=1} END {exit !f}'; do sleep 60; done
P=$(ps -eo pid,args | awk '$2=="xargs" && /run_station_keeping/ {print $1; exit}')
[ -n "$P" ] && for i in $(seq 6); do kill -USR1 "$P"; done
echo "widened xargs $P at $(date)"
