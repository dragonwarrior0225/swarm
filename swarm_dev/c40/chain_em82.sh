#!/bin/sh
# Empty-seed check for the v82 + night floor candidate, once the v76 fresh3a baseline is done.
cd /root/swarm_dev
until [ "$(ls c40/f3a_v76 | wc -l)" -ge 371 ]; do sleep 30; done
SP_PLO_N=0.6 c40/run_collect60.sh /root/swarm_dev/v82/drone_agent.py /root/swarm_dev/c40/em_v82b /root/swarm_dev/c40/empty100.txt 36
