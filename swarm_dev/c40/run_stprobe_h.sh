#!/bin/sh
# run_stprobe_h.sh HEIGHT P : the stand-off geometry probe from HEIGHT m over the ground -> c40/stprobe_hHEIGHT/SEED.json
mkdir -p /root/swarm_dev/c40/stprobe_h$1
head -100 /root/swarm_dev/c40/stprobe_seeds.txt | xargs -P ${2:-40} -I{} sh -c "[ -s /root/swarm_dev/c40/stprobe_h$1/{}.json ] || ST_H=$1 OMP_NUM_THREADS=1 nice -n 5 timeout 3000 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/an1207/station_probe.py {} /root/swarm_dev/c40/stprobe_h$1/{}.json > /dev/null 2>&1"
echo done > /root/swarm_dev/c40/stprobe_h$1/done.txt
