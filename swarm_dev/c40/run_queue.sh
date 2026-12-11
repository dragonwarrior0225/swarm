#!/bin/sh
# run_queue.sh QUEUE P : run every line "AGENT_PY OUT_DIR SEED" of QUEUE in order with P at once (collect100 logger).
# A seed whose OUT_DIR/SEED.json already exists is skipped, so the queue can be stopped and started again.
# Timeout 7200 s: on this 96-core (192-thread) Broadwell box a sim takes ~30 min under full load; the old 1500 s
# limit killed slow seeds and silently dropped them.
q=$1; P=$2
cd /root/swarm_dev
export SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1
awk '{print $2}' $q | sort -u | xargs mkdir -p
cat $q | xargs -P $P -L 1 sh -c '[ -s $1/$2.json ] || OMP_NUM_THREADS=1 timeout 7200 /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect100.py $0 $2 $1/$2.json > /dev/null 2>&1'
