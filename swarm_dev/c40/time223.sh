#!/bin/sh
# Timing check on the quiet machine (run only when no flights are running): each agent on its own two pinned cores.
cd /root/swarm_dev
S1=192823870098696947022844484723156115325   # night, 3 thieves (c40/cov223)
S2=100994987826164667011803285747529690835   # night, empty (c40/cov223)
i=0
for a in v223 v100 v228; do
  for s in $S1 $S2; do
    c0=$((i*2)); c1=$((i*2+1)); i=$((i+1))
    OMP_NUM_THREADS=2 taskset -c $c0,$c1 /root/swarm/miner_env/bin/python dbg/time_agent.py $a/drone_agent.py $s 1.0 c40/time223/${a}_${s}.json > c40/time223/${a}_${s}.log 2>&1 &
  done
done
wait
echo done > c40/time223/done
