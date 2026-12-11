#!/bin/sh
cd /root/swarm_dev
while pgrep -f "collect_zoom.py 11" >/dev/null; do sleep 10; done
xargs -P 3 -I{} sh run_collect2.sh {} < logs/collect_big2_rest.txt
