#!/bin/sh
# usage: sh run_ab60.sh AGENT SEEDFILE OUT_LOG P - seeds not yet in OUT_LOG, on the 6.0 simulator (/root/swarm, miner_env)
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
unset SWARM_ROOT
for s in $(cat "$2"); do grep -q "\"seed\": $s," "$3" 2>/dev/null || echo $s; done | xargs -P ${4:-2} -I{} sh run_eval.sh "$1" {} "$3"
