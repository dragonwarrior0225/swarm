#!/bin/sh
# Timing rule (d) for v233 on the quiet machine (no flights running), v228 alongside; then re-judge at owner scale.
cd /root/swarm_dev
S1=192823870098696947022844484723156115325
S2=100994987826164667011803285747529690835
S3=263598486407806302378350091491807257406
P=/root/swarm/miner_env/bin/python
OMP_NUM_THREADS=2 taskset -c 0,1 $P dbg/time_baseline.py /root/swarm_dev/calib/baseline > c40/time233/baseline_a.log 2>&1 &
OMP_NUM_THREADS=2 taskset -c 2,3 $P dbg/time_baseline.py /root/swarm_dev/calib/baseline > c40/time233/baseline_b.log 2>&1 &
c=4
for A in v233 v228; do for S in $S1 $S2 $S3; do
  OMP_NUM_THREADS=2 taskset -c $c,$((c+1)) $P dbg/time_agent.py $A/drone_agent.py $S 1.0 c40/time233/${A}_$S.json > c40/time233/${A}_$S.log 2>&1 &
  c=$((c+2))
done; done
wait
echo done > c40/time233/done
