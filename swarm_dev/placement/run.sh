#!/bin/sh
# run.sh AGENT_DIR : placement.py over placement/seeds40.txt, one output file per seed
cd /root/swarm_dev
for s in $(cat placement/seeds40.txt); do echo $s; done | xargs -P 40 -I{} sh -c "OMP_NUM_THREADS=1 /root/swarm/miner_env/bin/python placement.py /root/swarm_dev/$1/drone_agent.py {} 2>/dev/null | grep '^{' > placement/$1_{}.json"
echo "done $1 $(date)" >> placement/done.txt
