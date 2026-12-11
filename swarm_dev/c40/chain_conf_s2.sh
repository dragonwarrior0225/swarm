#!/bin/sh
cd /root/swarm_dev
while [ ! -f c40/time233/done ]; do sleep 20; done
echo "$(date -u +'%F %T UTC') workspace-86: timing check finished; stage 2 launched (c40/jobs_conf1208_s2.txt, 810 flights, marker .done, read python3 dbg/an1208/cmp_conf1208.py 2)" >> c40/k223_actions.log
exec sh c40/run_c202m.sh c40/jobs_conf1208_s2.txt 88 > c40/jobs_conf1208_s2.log 2>&1
