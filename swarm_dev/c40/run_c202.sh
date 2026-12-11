#!/bin/sh
# usage: run_c202.sh AGENT_DIR OUT_DIR SEEDS_FILE P   (collect202 on each seed)
AG=$1; OUT=$2; SEEDS=$3; P=${4:-10}
mkdir -p $OUT
cat $SEEDS | xargs -P $P -I{} sh -c "[ -s $OUT/{}.json ] || timeout 7200 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect202.py $AG/drone_agent.py {} $OUT/{}.json >> $OUT/log.txt 2>&1"
echo done >> $OUT/log.txt
