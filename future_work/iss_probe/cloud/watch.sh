. /home/rsc/Desktop/repos/warpequisd/build_cloud/run_iss/lib.sh; bad=0; nob=0
while true; do
  timeout 100 colab exec -s iss --timeout 80 -f poll.py > poll.log 2>&1
  if grep -q POLL_OK poll.log; then bad=0; get || echo "download failed $(date)"; else bad=$((bad+1)); fi
  B=$(bal); [ -n "$B" ] && nob=0 || nob=$((nob+1))
  [ $bad -ge 15 ] && { echo "LOST CONTACT"; tail -5 poll.log; stop; exit 3; }
  [ $nob -ge 20 ] && { echo "BALANCE UNREADABLE"; stop; exit 5; }
  [ -n "$B" ] && awk "BEGIN{exit !($B<$CAP)}" && { echo "CAP REACHED balance $B"; cat poll.log; stop; exit 4; }
  grep -q EXIT poll.log && { cat poll.log; echo "balance $B"; stop; date; exit 0; }
  sleep 150
done
