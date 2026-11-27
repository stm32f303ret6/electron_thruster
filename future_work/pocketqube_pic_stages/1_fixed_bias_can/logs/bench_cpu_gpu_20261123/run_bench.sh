#!/usr/bin/env bash
# CPU vs GPU timing benchmark, one run at a time.  Usage: run_bench.sh <case> <mode>
#   case: 14 | 40     mode: gpu | cpu8 | cpu16
B=/tmp/claude-1000/-home-rsc-Desktop-repos-warpequisd-electron-thruster-3/9b541003-5c91-4358-840d-217928e23d22/scratchpad/bench
STAGE=/home/rsc/Desktop/repos/warpequisd/electron_thruster_3/future_work/pocketqube_pic_stages/1_fixed_bias_can
OMPPY=/home/rsc/Desktop/repos/warpequisd/build_rz_omp/py
v=$1; mode=$2
case $v in 14) n=7500;; 40) n=11700;; esac
source ~/miniforge3/etc/profile.d/conda.sh; conda activate warpx-cpu-mpich-dev
cd "$STAGE"
export PYTHONNOUSERSITE=1
case $mode in
  gpu)   unset PYTHONPATH ;;
  cpu8)  export PYTHONPATH=$OMPPY OMP_NUM_THREADS=8  OMP_PROC_BIND=spread OMP_PLACES=threads ;;
  cpu16) export PYTHONPATH=$OMPPY OMP_NUM_THREADS=16 OMP_PROC_BIND=spread OMP_PLACES=threads ;;
esac
log=$B/bench_${v}V_${mode}.log
echo "[bench] $(date -u +%FT%TZ) start ${v}V $mode steps=$n" | tee -a $B/bench.log
python -c "import pywarpx, amrex.space2d as a; print('pywarpx', pywarpx.__file__); print('amrex backend', a.Config.gpu_backend, 'omp', a.Config.have_omp)" > $log 2>&1
/usr/bin/time -v python simulation.py --config $B/bench_${v}V.yaml --max-steps-override $n >> $log 2>&1
echo "[bench] $(date -u +%FT%TZ) end ${v}V $mode rc=$?" | tee -a $B/bench.log
