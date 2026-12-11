#!/bin/sh
# control: v100's lanes with the camera at -30 (is the gain from the route or from the tilt?)
cd /root/swarm_dev
cat c40/probe_seeds.txt | xargs -P 30 -I{} sh -c '[ -s c40/probe_r_v100t30/{}.json ] || OMP_NUM_THREADS=1 timeout 1200 /root/swarm/miner_env/bin/python dbg/collect_probe_r.py "$(cat c40/probe_r_v100t30/plan.json.txt)" {} c40/probe_r_v100t30/{}.json > /dev/null 2>&1'
echo done
