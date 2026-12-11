#!/bin/sh
# job.sh NAME SEED : fly variant NAME (agent path + env settings from variants.txt) on SEED, unless already logged or
# claimed by another runner (a lock directory per variant and seed, so several queues can share one variant)
cd /root/swarm_dev/ev62
grep -q "\"seed\": $2," "$1.jsonl" 2>/dev/null && exit 0
mkdir -p "locks/$1"
mkdir "locks/$1/$2" 2>/dev/null || exit 0
line=$(grep "^$1 " variants.txt)
[ -n "$line" ] || { echo "no variant $1" >&2; exit 1; }
agent=$(echo "$line" | awk '{print $2}')
envs=$(echo "$line" | cut -s -d' ' -f3-)
cd /root/swarm_dev
out=$(env $envs OMP_NUM_THREADS=1 /root/swarm/miner_env/bin/python eval_reports.py "$agent" "$2" 2>&1)
echo "$out" | grep '^{' >> /root/swarm_dev/ev62/$1.jsonl || echo "FAILED seed $2: $(echo "$out" | tail -2 | tr '\n' ' ')" >> /root/swarm_dev/ev62/$1.err
