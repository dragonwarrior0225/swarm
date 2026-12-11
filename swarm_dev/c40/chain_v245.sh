#!/bin/sh
cd /root/swarm_dev
until [ -f c40/jobs_d9_v244.txt.done ]; do sleep 30; done
echo "$(date -u +%FT%TZ) workspace-86: v245 dev flights started (c40/jobs_d9_v245.txt -> c40/d9_v245, P86)" >> c40/k223_actions.log
sh c40/run_c202m.sh c40/jobs_d9_v245.txt 86
