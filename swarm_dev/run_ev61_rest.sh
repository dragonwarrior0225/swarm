#!/bin/sh
# usage: sh run_ev61_rest.sh AGENT OUT_LOG [P] - val36 seeds not yet in OUT_LOG, on the 6.1 simulator
cd /root/swarm_dev
for s in $(cat val36_seeds.txt); do grep -q "\"seed\": $s," "$2" 2>/dev/null || echo $s; done | xargs -P ${3:-2} -I{} sh run_eval61.sh "$1" {} "$2"
