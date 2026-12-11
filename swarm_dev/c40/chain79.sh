#!/bin/sh
# Night thermal screens on the 100 night seeds of scr200, once the v77 night run is done:
# B = sweep with colour and thermal frames taking turns, C = thermal only without the sweep.
cd /root/swarm_dev
until [ "$(pgrep -fc 'collect60.py /root/swarm_dev/v77/')" -eq 0 ] && [ "$(ls c40/n5_v77 | wc -l)" -ge 250 ]; do sleep 20; done
SP_NFEED=alt c40/run_collect60.sh /root/swarm_dev/v78/drone_agent.py /root/swarm_dev/c40/sn_v78b /root/swarm_dev/c40/scr_n100.txt 17 &
SP_WEAVE=0 c40/run_collect60.sh /root/swarm_dev/v78/drone_agent.py /root/swarm_dev/c40/sn_v78c /root/swarm_dev/c40/scr_n100.txt 17 &
wait
