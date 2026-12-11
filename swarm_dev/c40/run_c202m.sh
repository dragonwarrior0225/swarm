#!/bin/sh
# usage: run_c202m.sh JOBS P   (JOBS lines: AGENT_DIR OUT_DIR SEED; collect202 on each)
cd /root/swarm_dev
awk '{print $2}' $1 | sort -u | xargs mkdir -p
cat $1 | xargs -P ${2:-88} -L 1 sh -c '[ -s $1/$2.json ] || timeout 7200 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect202.py $0/drone_agent.py $2 $1/$2.json >> $1/log.txt 2>&1'
echo done >> $1.done
