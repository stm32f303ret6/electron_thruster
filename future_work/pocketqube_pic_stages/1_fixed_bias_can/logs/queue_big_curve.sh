#!/usr/bin/env bash
# Big-can curve queue (README, "Big-can curve", pre-registered 2026-11-26 09:56 UTC).
# A user pause: `python run_chain.py pause --config <cfg> --epoch-steps <E>`; the chain
# seals, this script sees it incomplete and stops. Resume with this script again
# (a complete chain is skipped; an incomplete one is resumed).
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
ts () { date -u +%FT%TZ; }
stamp () { date -u +%Y%m%dT%H%M%SZ; }
status () { python run_chain.py status --config "$1" --epoch-steps "$2"; }
complete () { status "$1" "$2" | awk '$1=="reached"{split($2,a,"/"); f=(a[1]+0>0 && a[1]==a[2])} END{exit !f}'; }
started () { status "$1" "$2" | awk '$1=="reached"{split($2,a,"/"); f=(a[1]+0>0)} END{exit !f}'; }
cid () { status "$1" "$2" | awk 'NR==1{print $1}'; }

run_big () { local cfg=$1 E=$2 probe=$3 name act; name=$(basename "$cfg" .yaml)
    if complete "$cfg" "$E"; then echo "[queue] $(ts) $name already complete"; else
        act=start; started "$cfg" "$E" && act=resume
        local L=logs/${name}_$(stamp).log
        echo "[queue] $(ts) $act chain $cfg epoch $E -> $L"
        python run_chain.py $act --config "$cfg" --epoch-steps "$E" > "$L" 2>&1
        echo "[queue] $(ts) chain driver exited rc=$?"
        if ! complete "$cfg" "$E"; then
            echo "[queue] $(ts) $name not complete (paused?): queue stops here"
            status "$cfg" "$E"; exit 0
        fi
    fi
    local c; c=$(cid "$cfg" "$E")
    python analyze.py --chain "$c" > logs/${name}_analysis.log 2>&1
    echo "[queue] analysis rc=$? -> logs/${name}_analysis.log"
    if [ "$probe" = probe ]; then
        python osc_probe.py "$c" > logs/${name}_osc.log 2>&1
        echo "[queue] osc_probe rc=$? -> logs/${name}_osc.log"
    fi; }
run_big configs/big_4p4V_m25_mirror_nu1e6_cell1mm.yaml 17000 noprobe
run_big configs/big_40V_m25_mirror_nu1e6_cell1mm.yaml 48000 probe
echo "[queue] $(ts) big-can curve queue all done"
