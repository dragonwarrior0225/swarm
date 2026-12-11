#!/bin/sh
# run.sh AGENT_PY NAME SEEDFILE P : funnel.py over the seeds, P at a time -> funnel/NAME.jsonl
cd /root/swarm_dev
for s in $(cat "$3"); do grep -q "\"seed\": $s," "funnel/$2.jsonl" 2>/dev/null || echo $s; done | \
  xargs -P "$4" -I{} sh -c "OMP_NUM_THREADS=1 /root/swarm/miner_env/bin/python funnel.py $1 {} 2>/dev/null | grep '^{' >> funnel/$2.jsonl"
echo "done $2 $(date)" >> funnel/done.txt
