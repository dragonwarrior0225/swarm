#!/bin/sh
# after the v215 confirmation (h3): two dev tests side by side
cd /root/swarm_dev
until [ -f c40/jobs_h3.txt.done ]; do sleep 60; done
(SP_DAY_HOVER=120 SP_DAY_ONE_PASS=1 SP_DAY_ROUTE_REV=1 sh c40/run_queue5.sh c40/queue_d171.txt 88 > c40/queue_d171.log 2>&1; echo done > c40/queue_d171.done) &
(SP_DARK_LEVEL=0 sh c40/run_queue4.sh c40/queue_dfar.txt 88 > c40/queue_dfar.log 2>&1; echo done > c40/queue_dfar.done) &
wait
