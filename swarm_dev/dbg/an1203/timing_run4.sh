#!/bin/bash
# timing_run4.sh AGENT_PY TAG [AGENT_PY TAG ...] : pause every sim once, time each agent on idle pinned cores on the three
# timing seeds (1 day + 2 night; speed factor 1.0), then resume the sims (always, via trap).
S=/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad
cd /root/swarm_dev
L=$S/paused4_$$.txt
ps -eo pid,args | grep -E '^ *[0-9]+ /root/swarm/miner_env/bin/python (/root/swarm_dev/)?dbg/collect' | awk '{print $1}' > $L
trap 'cat $L | xargs -r kill -CONT; echo resumed $(wc -l < $L)' EXIT
cat $L | xargs -r kill -STOP
sleep 5
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2
P=/root/swarm/miner_env/bin/python
PAIRS="1,5 2,6 3,7 9,13 10,14 11,15 17,21 18,22 19,23"
c=1
while [ $# -ge 2 ]; do
  AGENT=$1; TAG=$2; shift 2
  for s in $(cat $S/time_seeds.txt); do
    SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 taskset -c $(echo $PAIRS | cut -d' ' -f$c) $P dbg/time_agent.py $AGENT $s 1.0 $S/t4_${TAG}_$s.json > $S/t4_${TAG}_$s.out 2> $S/t4_${TAG}_$s.err &
    c=$((c+1))
  done
done
wait
date
cat $S/t4_*_*.out
