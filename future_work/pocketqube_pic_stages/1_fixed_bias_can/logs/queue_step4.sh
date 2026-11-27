#!/usr/bin/env bash
# Step 4 restart-equivalence chain: runs after the step 2-3 queue (pid $1) exits.
while kill -0 "$1" 2>/dev/null; do sleep 60; done
cd "$(dirname "$0")/.."
source ~/miniforge3/etc/profile.d/conda.sh
conda activate warpx-cpu-mpich-dev
export PYTHONNOUSERSITE=1
C=configs/mass_14V_m25_mirror.yaml; E=28000
echo "[queue4] $(date -u +%FT%TZ) start restart-equivalence chain"
python run_chain.py start --config $C --epoch-steps $E
python run_chain.py status --config $C --epoch-steps $E
CID=$(python run_chain.py status --config $C --epoch-steps $E | head -1 | cut -d' ' -f1)
python analyze.py --chain "$CID" > logs/restart_equivalence_chain_analysis.log 2>&1
echo "[queue4] $(date -u +%FT%TZ) done chain=$CID rc=$?"
