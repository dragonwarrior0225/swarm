#!/bin/sh
# usage: sh run_ab61.sh AGENT SEEDFILE OUT_LOG P - seeds not yet in OUT_LOG, on the 6.1 simulator
cd /root/swarm_dev
for s in $(cat "$2"); do grep -q "\"seed\": $s," "$3" 2>/dev/null || echo $s; done | xargs -P ${4:-2} -I{} sh run_eval61.sh "$1" {} "$3"
