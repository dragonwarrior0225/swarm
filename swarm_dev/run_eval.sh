#!/bin/sh
cd /root/swarm_dev
out=$(python eval_reports.py "$1" "$2" 2>&1)
echo "$out" | grep '^{' >> "$3" || echo "FAILED seed $2: $(echo "$out" | tail -1)" >> "$3.err"
