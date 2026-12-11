#!/bin/bash
# timing_run3.sh AGENT_PY TAG : pause every sim, time AGENT_PY on idle pinned cores on the three timing seeds
# (1 day + 2 night; no baseline, sf is known = 1.0), then resume the sims (always, via trap).
S=/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad
AGENT=$1; TAG=$2
cd /root/swarm_dev
pgrep -f "^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect" > $S/paused3_$TAG.txt
trap 'cat $S/paused3_$TAG.txt | xargs -r kill -CONT; echo resumed $(wc -l < $S/paused3_$TAG.txt)' EXIT
cat $S/paused3_$TAG.txt | xargs -r kill -STOP
sleep 5
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2
P=/root/swarm/miner_env/bin/python
i=1
for s in $(cat $S/time_seeds.txt); do
  SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 taskset -c $i,$((i+4)) $P dbg/time_agent.py $AGENT $s 1.0 $S/t3_${TAG}_$s.json > $S/t3_${TAG}_$s.out 2> $S/t3_${TAG}_$s.err &
  i=$((i+1))
done
wait
date
cat $S/t3_${TAG}_*.out
