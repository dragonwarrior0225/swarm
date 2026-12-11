#!/bin/sh
# wait for the follow-up dev arms, then pick and launch the confirmation candidate (dbg/an1208/auto_confirm.py)
cd /root/swarm_dev
until [ -f c40/jobs_dfollow.txt.done ]; do sleep 30; done
sleep 5
python3 dbg/an1208/auto_confirm.py > c40/chain_dconf.out 2>&1
