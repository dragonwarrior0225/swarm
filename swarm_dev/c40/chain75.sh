#!/bin/sh
# When the crop runs in flight have finished, evaluate v75 (v57 + outfit) on all 535 theft seeds, then resume the
# crop collection on the remaining seeds.
cd /root/swarm_dev
until [ "$(pgrep -fc 'python /root/swarm_dev/dbg/collect_crops.py')" -le 6 ]; do sleep 15; done
c40/run_collect60.sh /root/swarm_dev/v75/drone_agent.py /root/swarm_dev/c40/e5_v75 /root/swarm_dev/c40/eval535.txt 70
crops/run.sh /root/swarm_dev/v57/drone_agent.py /root/swarm_dev/crops/tr3 /root/swarm_dev/crops/real3_seeds.txt 64
