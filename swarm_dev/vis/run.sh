#!/bin/sh
# run.sh SEEDFILE P : visibility study per seed
cat $1 | xargs -P $2 -I{} sh -c "[ -s /root/swarm_dev/vis/out/{}.json ] || OMP_NUM_THREADS=1 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/vis_study.py {} /root/swarm_dev/vis/out/{}.json /root/swarm_dev/vis/img2 > /dev/null 2>&1"
