#!/bin/sh
# Collect one 6.1 seed into data/$2 (main frames + 7x close-ups, body-only labels) on this server's /root/swarm (6.1.0).
# A lock directory claims the seed first, so several queues can share one seed list without collecting a seed twice.
cd /root/swarm_dev
mkdir -p "data/$2.locks"
grep -q "\"seed\": $1," "logs/collect_$2.jsonl" 2>/dev/null && exit 0
mkdir "data/$2.locks/$1" 2>/dev/null || exit 0
out=$(OMP_NUM_THREADS=1 NEG_KEEP=0.1 /root/swarm/miner_env/bin/python collect61.py "$1" "data/$2" "${AGENT:-v12/drone_agent.py}" 2>&1)
echo "$out" | grep '^{' >> "logs/collect_$2.jsonl" || echo "FAILED seed $1: $(echo "$out" | tail -1)" >> "logs/collect_$2.err"
