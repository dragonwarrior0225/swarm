#!/bin/sh
# Stage 1 of the v223 confirmation (c40/confirm223.json): no SP_ flags, the agents fly as packaged.
cd /root/swarm_dev
sh c40/run_c202m.sh c40/jobs_k223_s1.txt 88
echo done > c40/chain_k223_s1.done
