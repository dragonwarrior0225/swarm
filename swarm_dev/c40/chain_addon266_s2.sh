#!/bin/bash
# add-on test stage 2 (pre-registered: stage 1 z -0.37 lies in (-2.18, 0)): waits for every v260 stage-2 flight, builds the trigger jobs, runs them
cd /root/swarm_dev
until python3 c40/build_addon266.py 2 > c40/build_addon266_s2.log 2>&1; do sleep 60; done
exec /root/swarm/miner_env/bin/python c40/sched2.py c40/jobs_ca2.txt 88 88
