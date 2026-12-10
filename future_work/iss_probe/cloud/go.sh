#!/bin/bash
# ISS probe 3D runs on a Colab GPU, one after another (same commands as the local queue; outputs in runs/).
cd /content
[ -d site/pywarpx ] || { cat part_0* > site.txz; mkdir -p site; tar xJf site.txz -C site; }
[ -f env/ok ] || { pip install -q uv; uv venv -q --clear --python 3.12 env; uv pip install -q -p env/bin/python numpy scipy "cupy-cuda13x[ctk]==14.2.0" picmistandard==0.34.0 "periodictable~=1.5"; touch env/ok; }
export PYTHONPATH=/content/site LD_LIBRARY_PATH=/content/site:$(dirname $(find /content/env -name libcurand.so.10 | head -1)):/usr/lib64-nvidia
env/bin/python -c "import cupy; cupy.arange(5).sum(); import amrex.space3d, pywarpx; print('SETUP_OK')" || exit 9
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
sha1sum probe_3d.py iss_probe.py
mkdir -p runs
while read -r name args; do
  [ -z "$name" ] && continue
  [ -f runs/$name.done ] && continue
  echo "$(date -u +%H:%M) start $name"
  env/bin/python probe_3d.py $args --out runs/$name > runs/$name.log 2>&1; rc=$?
  echo "$(date -u +%H:%M) end $name rc=$rc"; touch runs/$name.done
done < jobs.txt
