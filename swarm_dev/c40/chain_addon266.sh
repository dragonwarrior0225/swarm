#!/bin/bash
# waits until EVERY stage-1 flight of q5 (cd1_*, cde_*, cdn_*) is on disk, builds the add-on jobs, then runs them ahead of q5's dev remainder
cd /root/swarm_dev
left() { awk '$2 ~ /c40\/(cd1_|cde_|cdn_)/ {print $2 "/" $3 ".json"}' c40/jobs_q5.txt | while read f; do [ -s "$f" ] || echo "$f"; done | wc -l; }
until [ "$(left)" -eq 0 ]; do sleep 60; done
until python3 c40/build_addon266.py 1 > c40/build_addon266.log 2>&1; do sleep 60; done
echo 16 > c40/jobs_q5.txt.cap
exec /root/swarm/miner_env/bin/python c40/sched2.py c40/jobs_ca1.txt 88 88
