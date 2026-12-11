#!/bin/sh
# Confirm v76 before shipping: the 100 empty seeds (false alarms), then the 200 untouched theft seeds of fresh2 for
# v76 and for v57 (paired), side by side.
cd /root/swarm_dev
( c40/run_collect60.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/c40/em_v76 /root/swarm_dev/c40/empty100.txt 36
  c40/run_collect60.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/c40/f2_v76 /root/swarm_dev/c40/fresh2.txt 36 ) &
c40/run_collect60.sh /root/swarm_dev/v57/drone_agent.py /root/swarm_dev/c40/f2_v57 /root/swarm_dev/c40/fresh2.txt 36 &
wait
