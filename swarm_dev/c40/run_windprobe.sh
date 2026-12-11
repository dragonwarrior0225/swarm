#!/bin/sh
# wind readings over the dock for a list of seeds:  sh c40/run_windprobe.sh SEEDS_FILE P
cd /root/swarm_dev
cat "$1" | xargs -P "$2" -I{} sh -c '[ -s c40/windprobe/{}.json ] || /root/swarm/miner_env/bin/python dbg/an1207/wind_probe.py {} c40/windprobe/{}.json > /dev/null 2>&1'
echo done > c40/windprobe/done.txt
