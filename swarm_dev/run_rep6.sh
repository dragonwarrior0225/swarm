#!/bin/sh
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
while pgrep -f "eval_reports.py agent_v6.py 9" >/dev/null || [ "$(wc -l < logs/eval_v6a.jsonl)" -lt 36 ]; do sleep 10; done
rm -f logs/eval_v6_truth.jsonl*
tr ' ' '\n' < rep6_seeds.txt | xargs -P 2 -I{} sh run_eval.sh agent_v6.py {} logs/eval_v6_truth.jsonl
