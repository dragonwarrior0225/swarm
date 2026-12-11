#!/bin/bash
# resumes the paused v263 (follow-up look) dev screen once both stage-2 read-outs can be made
cd /root/swarm_dev
until python3 c40/read_cd.py 12 > /dev/null 2>&1 && python3 c40/read_addon.py 12 > /dev/null 2>&1; do sleep 120; done
echo 88 > c40/jobs_s263.txt.own
echo 88 > c40/jobs_s263.txt.cap
