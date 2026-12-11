#!/bin/sh
# usage: sh run_ev61_pair.sh AGENT OUT_LOG [P]  - 36 val seeds on the 6.1 simulator
cd /root/swarm_dev
rm -f "$2" "$2.err"
tr ' ' '\n' < val36_seeds.txt | xargs -P ${3:-2} -I{} sh run_eval61.sh "$1" {} "$2"
