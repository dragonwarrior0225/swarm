#!/bin/sh
# Start stage 2 of the v223 confirmation once the timing check on the quiet machine is done.
cd /root/swarm_dev
while [ ! -f c40/time223/done ]; do sleep 15; done
echo "$(date -u +'%F %T UTC') workspace-86: timing check done; launching stage 2 (c40/chain_k223_s2.sh, 560 flights)" >> c40/k223_actions.log
sh c40/chain_k223_s2.sh > c40/chain_k223_s2.log 2>&1
