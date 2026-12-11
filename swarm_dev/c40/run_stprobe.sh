#!/bin/sh
# run_stprobe.sh P : stand-off geometry probe on the seeds of c40/stprobe_seeds.txt -> c40/stprobe/SEED.json
cat /root/swarm_dev/c40/stprobe_seeds.txt | xargs -P ${1:-30} -I{} sh -c "[ -s /root/swarm_dev/c40/stprobe/{}.json ] || OMP_NUM_THREADS=1 nice -n 5 timeout 3000 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/an1207/station_probe.py {} /root/swarm_dev/c40/stprobe/{}.json > /dev/null 2>&1"
echo done > /root/swarm_dev/c40/stprobe/done.txt
