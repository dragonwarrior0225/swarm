#!/bin/sh
# Wait for the arm A evaluation runner to exit, then collect thermal identity crops (dbg/collect_thid.py) on 720 unused
# night theft seeds with v100 flying.  Output: data/thid/SEED.json + SEED.npz
cd /root/swarm_dev
while kill -0 1465746 2>/dev/null; do sleep 60; done
sleep 30
unset THID_STOP_S
sh c40/run_queue4.sh c40/queue_thid.txt 90 > c40/queue_thid.log 2>&1
