#!/bin/sh
# run_hop.sh AGENT OUT_DIR SEEDFILE P
agent=$1; out=$2; seeds=$3; P=$4
mkdir -p $out
cat $seeds | xargs -P $P -I{} sh -c "[ -s $out/{}.json ] || OMP_NUM_THREADS=1 timeout 1500 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/hop.py $agent {} $out/{}.json > /dev/null 2>&1"
