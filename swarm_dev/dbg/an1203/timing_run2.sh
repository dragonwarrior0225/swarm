#!/bin/bash
# timing_run2.sh AGENT_PY TAG : pause every sim, time the baseline model and AGENT_PY on idle cores on the same three
# seeds as the v100 timing run (1 day + 2 night), then resume the sims (always, via trap).
S=/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad
AGENT=$1; TAG=$2
cd /root/swarm_dev
pgrep -f "^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect" > $S/paused_$TAG.txt
trap 'cat $S/paused_$TAG.txt | xargs -r kill -CONT; echo resumed $(wc -l < $S/paused_$TAG.txt)' EXIT
cat $S/paused_$TAG.txt | xargs -r kill -STOP
sleep 5
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2
P=/root/swarm/miner_env/bin/python
taskset -c 0,4 $P dbg/time_baseline.py $S/baseline > $S/t2_baseline_$TAG.json 2> $S/t2_baseline_$TAG.err &
i=1
for s in $(cat $S/time_seeds.txt); do
  SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 taskset -c $i,$((i+4)) $P dbg/time_agent.py $AGENT $s 1.0 $S/t2_${TAG}_$s.json > $S/t2_${TAG}_$s.out 2> $S/t2_${TAG}_$s.err &
  i=$((i+1))
done
wait
date
cat $S/t2_baseline_$TAG.json; cat $S/t2_${TAG}_*.out
