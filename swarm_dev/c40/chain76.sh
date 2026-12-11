#!/bin/sh
# When the v75 run is done, evaluate v76 (v57 + outfit from attr_b) on all 535 theft seeds, then resume the crop
# collection on the remaining seeds.
cd /root/swarm_dev
until [ "$(pgrep -fc 'collect60.py /root/swarm_dev/v75/')" -eq 0 ] && [ "$(ls c40/e5_v75 | wc -l)" -ge 530 ]; do sleep 15; done
c40/run_collect60.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/c40/e5_v76 /root/swarm_dev/c40/eval535.txt 70
crops/run.sh /root/swarm_dev/v57/drone_agent.py /root/swarm_dev/crops/tr3 /root/swarm_dev/crops/real3_seeds.txt 64
