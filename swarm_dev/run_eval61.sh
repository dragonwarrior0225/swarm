#!/bin/sh
# run_eval.sh on the 6.1.0 simulator (worktree /root/swarm61, env /root/swarm61_env).
cd /root/swarm_dev
export SWARM_ROOT=/root/swarm61 PATH=/root/swarm61_env/bin:$PATH
out=$(python eval_reports.py "$1" "$2" 2>&1)
echo "$out" | grep '^{' >> "$3" || echo "FAILED seed $2: $(echo "$out" | tail -1)" >> "$3.err"
