#!/bin/sh
# Evaluate an agent on the 36 val seeds, 2 at a time, once the collector is down to 3 sims.
# usage: sh run_v6a.sh AGENT OUT_LOG  (extra SP_* knobs come from the environment)
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
sleep 20
while [ "$(pgrep -fc 'collect_zoom.py')" -gt 3 ]; do sleep 10; done
rm -f "$2" "$2.err"
tr ' ' '\n' < val36_seeds.txt | xargs -P 2 -I{} sh run_eval.sh "$1" {} "$2"
