#!/bin/sh
# Collect one seed into data/big and append its result line (or its failure) to logs/collect_big.jsonl.
cd /root/swarm_dev
out=$(NEG_KEEP=0.1 python collect_zoom.py "$1" data/big 2>&1)
echo "$out" | grep '^{' >> logs/collect_big.jsonl || echo "FAILED seed $1: $(echo "$out" | tail -1)" >> logs/collect_big.jsonl
