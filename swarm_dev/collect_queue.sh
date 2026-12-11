#!/bin/sh
# collect_queue.sh SEEDFILE DATASET P : collect the seeds not yet logged, P at a time
cd /root/swarm_dev
for s in $(cat "$1"); do grep -q "\"seed\": $s," "logs/collect_$2.jsonl" 2>/dev/null || echo $s; done | xargs -P "$3" -I{} sh run_collect_here.sh {} "$2"
echo "done $(date)" > "logs/collect_$2.done"
