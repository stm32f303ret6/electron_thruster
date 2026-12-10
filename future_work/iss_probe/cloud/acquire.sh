. /home/rsc/Desktop/repos/warpequisd/build_cloud/run_iss/lib.sh
end=$(( $(date +%s) + 2*3600 )); ok=0
while [ $(date +%s) -lt $end ]; do
  timeout 260 colab new -s iss --gpu A100 </dev/null > new.log 2>&1
  grep -q READY new.log && { ok=1; break; }
  timeout 60 colab stop -s iss </dev/null >/dev/null 2>&1; sleep 60
done
date; [ $ok = 1 ] || { echo "NO A100 in 2 h"; tail -2 new.log | cut -c1-200; stop; exit 2; }
for f in ../run/part_00 ../run/part_01 ../run/part_02 ../run/part_03 ../run/part_04 go.sh jobs.txt probe_3d.py iss_probe.py; do u=0; for i in 1 2 3 4; do timeout 200 colab upload -s iss $f /content/$(basename $f) </dev/null 2>&1 | grep -q Uploaded && { u=1; break; }; sleep 3; done; [ $u = 1 ] || { echo "UPLOAD FAILED $f"; stop; exit 3; }; done
for i in 1 2 3 4 5; do timeout 60 colab exec -s iss --timeout 40 -f start.py 2>&1 | grep STARTED && break; sleep 5; done
bad=0
for i in $(seq 1 60); do
  sleep 20; timeout 60 colab exec -s iss --timeout 40 -f poll.py > poll.log 2>&1
  grep -q POLL_OK poll.log || { bad=$((bad+1)); [ $bad -ge 10 ] && break; continue; }; bad=0
  grep -qE 'exit 9|EXIT' poll.log && break
  [ $(grep -c progress poll.log) -ge 2 ] && { date; cat poll.log; echo "balance $(bal)"; echo SIM_RUNNING; exit 0; }
done
echo FAILED; tail -15 poll.log; get; stop; date; exit 3
