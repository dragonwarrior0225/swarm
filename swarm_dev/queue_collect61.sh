#!/bin/sh
# Wait for the A/B evals to finish, then collect the 6.1 zoom data at -P 10.
cd /root/swarm_dev
while ps -eo args | grep -q "[e]val_reports.py"; do sleep 30; done
for s in $(cat c61_seeds.txt); do grep -q "\"seed\": $s," logs/collect61.jsonl 2>/dev/null || echo $s; done | xargs -P 10 -I{} sh run_collect61.sh {}
echo collect61 done > logs/collect61.done
