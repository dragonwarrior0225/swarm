#!/bin/sh
# wait for the crew-watch dev screen, then apply the pre-registered follow-up rule (dbg/an1208/auto_followup.py)
cd /root/swarm_dev
until [ -f c40/jobs_dcrew.txt.done ]; do sleep 30; done
sleep 5
python3 dbg/an1208/auto_followup.py > c40/chain_dfollow.out 2>&1
