#!/bin/sh
# usage: sh run_ab61env.sh "ENV=VAL ..." AGENT SEEDFILE OUT_LOG P - like run_ab61.sh with extra agent env knobs
cd /root/swarm_dev
for kv in $1; do export "$kv"; done
for s in $(cat "$3"); do grep -q "\"seed\": $s," "$4" 2>/dev/null || echo $s; done | xargs -P ${5:-2} -I{} sh run_eval61.sh "$2" {} "$4"
