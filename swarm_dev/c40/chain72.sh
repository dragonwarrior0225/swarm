#!/bin/sh
# When the crop collection has finished, evaluate v72 (v57 + no report on a weak far first look) on all 535 theft
# seeds, then on the 100 empty seeds.
cd /root/swarm_dev
until [ "$(ls crops/tr2 | wc -l)" -ge 515 ] && [ "$(pgrep -fc 'dbg/collect_crops.py')" -le 2 ]; do sleep 20; done
c40/run_collect60.sh /root/swarm_dev/v72/drone_agent.py /root/swarm_dev/c40/e5_v72 /root/swarm_dev/c40/eval535.txt 72
c40/run_collect60.sh /root/swarm_dev/v72/drone_agent.py /root/swarm_dev/c40/em_v72 /root/swarm_dev/c40/empty100.txt 72
