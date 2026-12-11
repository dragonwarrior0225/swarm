#!/bin/sh
# start v20Z on the A/B seeds once the v19 baseline queue has finished
cd /root/swarm_dev/ev62
until grep -q "done v19" queue.done 2>/dev/null; do sleep 30; done
nice -n 6 ./queue.sh ab195.txt 30 v20Z > queue_v20Z.log 2>&1
