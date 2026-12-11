#!/bin/sh
# run_queue2.sh QUEUE P : as run_queue.sh (lines "AGENT_PY OUT_DIR SEED", skip done seeds, timeout 7200 s), plus
#  - each sim pinned to one NUMA node (xargs slot % 4) with taskset, so its memory stays local on this 4-socket box;
#  - a job waits while P collect100 sims already run (any queue), so it can take over from an older queue gradually;
#  - start/end times per seed in c40/qtimes.log ("start|end EPOCH NODE AGENT OUT SEED").
q=$1; P=$2
cd /root/swarm_dev
export SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 QP=$P
awk '{print $2}' $q | sort -u | xargs mkdir -p
cat $q | xargs -P $P -L 1 --process-slot-var=SLOT sh -c '
[ -s $1/$2.json ] && exit 0
while [ $(pgrep -fc "^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect100.py") -ge $QP ]; do sleep 15; done
[ -s $1/$2.json ] && exit 0
pgrep -f "^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect100.py $0 $2 $1/" > /dev/null && exit 0
node=$((SLOT % 4)); cpus=$(cat /sys/devices/system/node/node$node/cpulist)
echo "start $(date +%s) $node $0 $1 $2" >> c40/qtimes.log
OMP_NUM_THREADS=1 timeout 7200 taskset -c $cpus /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect100.py $0 $2 $1/$2.json > /dev/null 2>&1
echo "end $(date +%s) $node $0 $1 $2" >> c40/qtimes.log'
