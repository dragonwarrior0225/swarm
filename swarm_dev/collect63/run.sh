#!/bin/sh
# run.sh AGENT_DIR SEEDFILE P : collect63.py over the seeds -> collect63/AGENT_DIR/SEED.json
cd /root/swarm_dev
mkdir -p collect63/$1
for s in $(cat "$2"); do [ -s "collect63/$1/$s.json" ] || echo $s; done | xargs -P "$3" -I{} sh -c "OMP_NUM_THREADS=1 /root/swarm/miner_env/bin/python collect63.py /root/swarm_dev/$1/drone_agent.py {} collect63/$1/{}.json 2>collect63/$1/{}.err; [ -s collect63/$1/{}.json ] && rm -f collect63/$1/{}.err"
echo "done $1 $(date)" >> collect63/done.txt
