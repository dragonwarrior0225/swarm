#!/bin/sh
# after hm97 finishes: v97 (log-only provenance) + collect97 on prov_seeds
cd /root/swarm_dev
/root/swarm_dev/c40/wait_dir.sh /root/swarm_dev/c40/hm97_v93 67
export SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1
c40/run_collect97.sh v97/drone_agent.py c40/pv97 c40/prov_seeds.txt 66
