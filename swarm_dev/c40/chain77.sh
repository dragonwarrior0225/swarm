#!/bin/sh
# After the v76 confirmation runs: v77 (v76 + 18 m night lanes) on the 256 night seeds of eval535, and v76 close-ups
# on 500 new theft seeds (crops/tr4) for the garment net, side by side.
cd /root/swarm_dev
until [ "$(pgrep -fc 'c40/chain76b.s[h]')" -eq 0 ]; do sleep 20; done
mkdir -p c40/n5_v77 crops/tr4
c40/run_collect60.sh /root/swarm_dev/v77/drone_agent.py /root/swarm_dev/c40/n5_v77 /root/swarm_dev/c40/eval535_night.txt 34 &
crops/run.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/crops/tr4 /root/swarm_dev/crops/real4_seeds.txt 36 &
wait
