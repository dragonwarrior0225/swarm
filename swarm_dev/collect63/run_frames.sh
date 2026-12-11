#!/bin/sh
# run_frames.sh AGENT_DIR OUTNAME SEEDFILE P : frames63.py over the seeds -> collect63/OUTNAME/SEED.json
# (a lock directory per seed, so several runners can share one list)
cd /root/swarm_dev
mkdir -p collect63/$2 collect63/$2.locks
for s in $(cat "$3"); do [ -s "collect63/$2/$s.json" ] || echo $s; done | xargs -P "$4" -I{} sh -c "mkdir collect63/$2.locks/{} 2>/dev/null || exit 0; OMP_NUM_THREADS=1 /root/swarm/miner_env/bin/python frames63.py /root/swarm_dev/$1/drone_agent.py {} collect63/$2/{}.json 2>collect63/$2/{}.err; [ -s collect63/$2/{}.json ] && rm -f collect63/$2/{}.err"
echo "done $2 $(date)" >> collect63/done.txt
