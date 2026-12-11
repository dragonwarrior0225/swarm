#!/bin/sh
# Start stage 1 of the v221 confirmation once the dev flights in the air have landed and the two smoke flights of v221
# are clean (landed, flew the night patrol). Writes c40/launch_k221.abort instead if the smoke test is bad.
cd /root/swarm_dev
while [ "$(pgrep -fc 'dbg/collect202.py v218')" -gt 3 ]; do sleep 20; done
n=0
while [ "$(ls c40/smoke221/*.json 2>/dev/null | wc -l)" -lt 2 ] && [ $n -lt 90 ]; do sleep 20; n=$((n + 1)); done
if python3 - <<'PY'
import json, glob, sys
fs = glob.glob("/root/swarm_dev/c40/smoke221/*.json")
ok = len(fs) == 2
for f in fs:
    r = json.load(open(f))
    ok = ok and r.get("landed") and r.get("end") == "landed" and r.get("mode") == "night" and "truth_reports" in r
sys.exit(0 if ok else 1)
PY
then
  date -u > c40/launch_k221.started
  sh c40/chain_k221_s1.sh
else
  date -u > c40/launch_k221.abort
fi
