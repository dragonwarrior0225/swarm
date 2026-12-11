#!/bin/sh
# run_collect95.sh AGENT OUT_DIR SEEDFILE P : with the collector that labels every close-up (dbg/collect95.py)
agent=$1; out=$2; seeds=$3; P=$4
mkdir -p $out
cat $seeds | xargs -P $P -I{} sh -c "[ -s $out/{}.json ] || OMP_NUM_THREADS=1 timeout 1800 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect95.py $agent {} $out/{}.json > /dev/null 2>&1"
