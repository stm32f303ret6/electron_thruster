#!/usr/bin/env bash
# Big-can start queue (README, "Big-can start", pre-registered 2026-11-25 19:45 UTC).
#   A  pause/resume equivalence check (slender 14 V, 1 mm, as a chain, paused once)
#   B  big can 14 V, 1 mm      C  big can 14 V, 0.5 mm
# A user pause during B or C: `python run_chain.py pause --config <cfg> --epoch-steps <E>`;
# the chain seals, this script sees it incomplete and stops.
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
ts () { date -u +%FT%TZ; }
stamp () { date -u +%Y%m%dT%H%M%SZ; }
status () { python run_chain.py status --config "$1" --epoch-steps "$2"; }
complete () { status "$1" "$2" | awk '$1=="reached"{split($2,a,"/"); f=(a[1]+0>0 && a[1]==a[2])} END{exit !f}'; }
cid () { status "$1" "$2" | awk 'NR==1{print $1}'; }

# ---------------------------------------------------------------- A
EQ=configs/num_14V_m25_mirror_nu1e6_ec_cell1mm.yaml; EQE=50000
LA=logs/eqv_chain_$(stamp).log
echo "[queue] $(ts) A: chain start $EQ, epoch $EQE -> $LA"
python run_chain.py start --config $EQ --epoch-steps $EQE > "$LA" 2>&1 &
drv=$!
until status $EQ $EQE | grep -qE 'epoch +0 .*sealed_by=schedule'; do
    kill -0 $drv 2>/dev/null || break; sleep 30; done
sleep 480
echo "[queue] $(ts) A: pause sent"
python run_chain.py pause --config $EQ --epoch-steps $EQE
wait $drv; echo "[queue] $(ts) A: driver exited rc=$?"
status $EQ $EQE
npause=$(status $EQ $EQE | grep -c 'sealed_by=pause')
echo "[queue] $(ts) A: resume"
python run_chain.py resume --config $EQ --epoch-steps $EQE >> "$LA" 2>&1
echo "[queue] $(ts) A: resume exited rc=$?"
status $EQ $EQE
A_ok=1
complete $EQ $EQE || { A_ok=0; echo "[queue] A: chain not complete"; }
[ "$npause" -ge 1 ] || { A_ok=0; echo "[queue] A: no epoch sealed by pause"; }
C_EQ=$(cid $EQ $EQE)
python analyze.py --chain "$C_EQ" > logs/eqv_chain_analysis.log 2>&1
echo "[queue] A: analysis rc=$? -> logs/eqv_chain_analysis.log"
grep -q '^VERDICT: PASS' logs/eqv_chain_analysis.log || { A_ok=0; echo "[queue] A: analysis not PASS"; }
python - "$C_EQ" <<'EOF' || A_ok=0
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path.cwd().parents[2] / "pic_sims")); sys.path.insert(0, ".")
import ladder_contract as lc
import analyze as an
evs = lc.load_chain(Path("outputs"), sys.argv[1])
ok = True
for a, b in zip(evs[:-1], evs[1:]):
    last = int(an.read_csv(Path(a.diags_dir) / "ledger.csv")["step"][-1])
    if last != an.first_iteration(b):
        ok = False; print(f"ledger gap/overlap: {a.run_id} ends {last}, {b.run_id} starts {an.first_iteration(b)}")
led = an.read_ledger(evs)
if (np.diff(led["step"]) <= 0).any():
    ok = False; print("ledger steps not increasing")
print(f"LEDGER_CONTINUITY {'OK' if ok else 'FAIL'}: {len(evs)} epochs, last step {int(led['step'][-1])}")
sys.exit(0 if ok else 1)
EOF
I_ch=$(awk '$1=="electron_current_A"{print $2; exit}' logs/eqv_chain_analysis.log)
dev=$(python -c "print(f'{float(\"${I_ch:-nan}\")/0.0003583963190735773-1:+.4f}')")
echo "[queue] A: chain I = $I_ch A, plain 0.0003583963 A, change $dev"
python -c "import sys; sys.exit(0 if abs(float('$dev'))<=0.01 else 1)" 2>/dev/null || A_ok=0
if [ $A_ok = 1 ]; then mode=chain; why="all required items met, change $dev within 1 %"
else mode=plain; why="a required item failed or change $dev outside 1 %"; fi
{ echo $mode; echo "# $(ts) equivalence check: $why (README, \"Big-can start\")"; } > logs/decision_chain.txt
echo "[queue] $(ts) A decision: $mode ($why)"

# ---------------------------------------------------------------- B, C
run_big () { local cfg=$1 E=$2 name; name=$(basename "$cfg" .yaml)
    if [ "$mode" = chain ]; then
        local L=logs/${name}_$(stamp).log
        echo "[queue] $(ts) start chain $cfg epoch $E -> $L"
        python run_chain.py start --config "$cfg" --epoch-steps "$E" > "$L" 2>&1
        echo "[queue] $(ts) chain driver exited rc=$?"
        if complete "$cfg" "$E"; then
            python analyze.py --chain "$(cid "$cfg" "$E")" > logs/${name}_analysis.log 2>&1
            echo "[queue] analysis rc=$? -> logs/${name}_analysis.log"
        else
            echo "[queue] $(ts) $name not complete (paused?): queue stops here"
            status "$cfg" "$E"; exit 0
        fi
    else
        bash run_queue.sh "$cfg"
    fi; }
run_big configs/big_14V_m25_mirror_nu1e6_cell1mm.yaml 26000
run_big configs/big_14V_m25_mirror_nu1e6.yaml 51000
echo "[queue] $(ts) big-can 14 V queue all done"
