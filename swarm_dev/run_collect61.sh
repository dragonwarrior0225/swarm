#!/bin/sh
# Collect one 6.1 seed into data/c61 and append its result line (or failure) to logs/collect61.jsonl.
cd /root/swarm_dev
export SWARM_ROOT=/root/swarm61 PATH=/root/swarm61_env/bin:$PATH
out=$(NEG_KEEP=0.1 python collect61.py "$1" data/c61 2>&1)
echo "$out" | grep '^{' >> logs/collect61.jsonl || echo "FAILED seed $1: $(echo "$out" | tail -1)" >> logs/collect61.err
