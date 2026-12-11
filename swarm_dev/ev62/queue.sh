#!/bin/sh
# queue.sh SEEDFILE P NAME... : every seed of SEEDFILE for each variant, interleaved, P at a time
cd /root/swarm_dev/ev62
F=$1; P=$2; shift 2
for s in $(cat "$F"); do for v in "$@"; do echo "$v $s"; done; done | xargs -P "$P" -L 1 sh job.sh
echo "done $* $(date)" >> queue.done
