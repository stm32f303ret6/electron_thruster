export PATH="$HOME/.local/share/colab-cli-venv/bin:$PATH"; cd /home/rsc/Desktop/repos/warpequisd/build_cloud/run_iss; mkdir -p results; CAP=19
stop(){ for i in 1 2 3 4 5 6 7 8; do timeout 60 colab stop -s iss </dev/null 2>&1 | tail -1; timeout 60 colab sessions </dev/null 2>&1 | grep -q 'No active' && { echo VM_STOPPED; return; }; sleep 10; done; echo "VM MAY STILL BE RUNNING"; }
get(){ for i in 1 2 3; do timeout 180 colab download -s iss /content/res.tgz res.tgz </dev/null >/dev/null 2>&1 && tar xzf res.tgz -C results 2>/dev/null && return 0; sleep 5; done; return 1; }
bal(){ timeout 60 colab usage </dev/null 2>&1 | grep -oE 'balance: [0-9.]+' | grep -oE '[0-9.]+'; }
