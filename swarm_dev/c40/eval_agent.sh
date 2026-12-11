#!/bin/sh
# eval_agent.sh NAME P : the agent in /root/swarm_dev/NAME on the 535 theft seeds of eval535 (c40/e5_NAME), then the 100
# empty seeds (c40/em_NAME), P sims at once. Compare with: c40/cmp60.py e5_v76 e5_NAME ; c40/x5n.py c40/e5_NAME c40/em_NAME
cd /root/swarm_dev
name=$1; P=$2
c40/run_collect60.sh /root/swarm_dev/$name/drone_agent.py /root/swarm_dev/c40/e5_$name /root/swarm_dev/c40/eval535.txt $P
c40/run_collect60.sh /root/swarm_dev/$name/drone_agent.py /root/swarm_dev/c40/em_$name /root/swarm_dev/c40/empty100.txt $P
