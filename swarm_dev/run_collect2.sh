#!/bin/sh
# Collect one seed into data/big2 and append its result line (or its failure) to logs/collect_big2.jsonl.
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
out=$(NEG_KEEP=0.1 python collect_zoom.py "$1" data/big2 2>&1)
echo "$out" | grep '^{' >> logs/collect_big2.jsonl || echo "FAILED seed $1: $(echo "$out" | tail -1)" >> logs/collect_big2.jsonl
