#!/bin/sh
# usage: run_probe.sh PLAN_JSON OUT_DIR SEEDS_FILE P
PLAN=$1; OUT=$2; SEEDS=$3; P=${4:-16}
mkdir -p $OUT
cat $SEEDS | xargs -P $P -I{} sh -c "[ -s $OUT/{}.json ] || timeout 3000 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect_probe.py $PLAN {} $OUT/{}.json >> $OUT/log.txt 2>&1"
echo done >> $OUT/log.txt
