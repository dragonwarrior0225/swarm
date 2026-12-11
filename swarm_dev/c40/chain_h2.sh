#!/bin/sh
# after the h1 runner (queue_h1) has ended: fly pkg/v163 on the same seeds (c40/confirm163.json)
cd /root/swarm_dev
while pgrep -f "run_queue5.sh c40/queue_h1.txt" > /dev/null; do sleep 60; done
sh c40/run_queue5.sh c40/queue_h2.txt 90 > c40/queue_h2.log 2>&1
