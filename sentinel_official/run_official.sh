#!/bin/sh
# Fly AGENT_PY on official epoch-27 Sentinel worlds (dev only), low priority, skipping worlds already done.
# usage: sh run_official.sh AGENT_PY OUT_DIR [PARALLEL=8] [INDEX_FILE=all_indexes_shuffled.txt]
# The index file is in a fixed shuffled order, so a partial run is an unbiased sample.
AGENT=$1; OUT=$2; P=${3:-8}; IDX=${4:-/workspace/sentinel_official/all_indexes_shuffled.txt}
[ -f "$AGENT" ] || { echo "no agent file: $AGENT"; exit 1; }
mkdir -p "$OUT"
xargs -P "$P" -I{} sh -c '[ -s "$1/$2.json" ] || nice -n 10 timeout 7200 /root/swarm/miner_env/bin/python /workspace/sentinel_official/fly_official.py "$0" "$2" "$1/$2.json" > "$1/$2.log" 2>&1' "$AGENT" "$OUT" {} < "$IDX"
