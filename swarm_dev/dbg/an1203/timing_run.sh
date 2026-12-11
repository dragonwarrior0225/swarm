#!/bin/bash
# Pause every sim, time the baseline model and v100 on idle cores, then resume the sims (always, via trap).
S=/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad
cd /root/swarm_dev
pgrep -f "^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect" > $S/paused.txt
trap 'cat $S/paused.txt | xargs -r kill -CONT; echo resumed $(wc -l < $S/paused.txt)' EXIT
cat $S/paused.txt | xargs -r kill -STOP
sleep 5
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2
P=/root/swarm/miner_env/bin/python
taskset -c 0,4 $P dbg/time_baseline.py $S/baseline > $S/t_baseline.json 2> $S/t_baseline.err &
i=1
for s in $(cat $S/time_seeds.txt); do
  SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 taskset -c $i,$((i+4)) $P dbg/time_agent.py v100/drone_agent.py $s 1.0 $S/t_v100_$s.json > $S/t_v100_$s.out 2> $S/t_v100_$s.err &
  i=$((i+1))
done
wait
date
