#!/bin/sh
# Start the v241/v242 dev screen when confirmation stage 2 has finished (its .done marker).
cd /root/swarm_dev
while [ ! -f c40/jobs_conf1208_s2.txt.done ]; do sleep 30; done
sleep 60
echo "$(date -u +'%F %T UTC') workspace-86: stage 2 finished; dev screen of the nearer stand launched (c40/jobs_dnear.txt, 408 flights, plan c40/dev_near1208.json, marker c40/jobs_dnear.txt.done). Dev only." >> c40/k223_actions.log
exec sh c40/run_c202m.sh c40/jobs_dnear.txt 88 > c40/jobs_dnear.log 2>&1
