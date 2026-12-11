#!/bin/bash
# starts the v263 dev screen once the v264 screen has all its flights: side scheduler, at most 12 own flights, machine total 96
cd /root/swarm_dev
until [ "$(ls c40/s264 2>/dev/null | grep -c json)" -ge 146 ]; do sleep 30; done
exec /root/swarm/miner_env/bin/python c40/sched2.py c40/jobs_s263.txt 96 12
