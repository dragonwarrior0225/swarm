#!/bin/sh
# run_queue3.sh QUEUE P : run every line "AGENT_PY OUT_DIR SEED" of QUEUE in order, at most P collect100 sims at once
# counting sims of ANY queue (so it can take over from an older queue), each sim pinned to one NUMA node.
#  - skip a seed whose OUT_DIR/SEED.json exists or that is already being simulated (no duplicates);
#  - slots are claimed under a lock (c40/.qlock) and the lock is held until the new sim is visible, so jobs that wait
#    together cannot all start at once (run_queue2.sh overshot to 138 that way);
#  - taskset to node SLOT % 4 keeps a sim's memory local on this 4-socket box; timeout 7200 s (a sim takes ~30 min
#    under full load; the old 1500 s limit dropped slow seeds);
#  - start/end times per seed in c40/qtimes.log ("start|end EPOCH NODE AGENT OUT SEED").
q=$1; P=$2
cd /root/swarm_dev
export SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 QP=$P
awk '{print $2}' $q | sort -u | xargs mkdir -p
cat $q | xargs -P $P -L 1 --process-slot-var=SLOT sh -c '
SIM="^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect100.py"
[ -s $1/$2.json ] && exit 0
exec 9> /root/swarm_dev/c40/.qlock
while :; do
  flock 9
  if [ -s $1/$2.json ] || pgrep -f "$SIM $0 $2 $1/" > /dev/null; then flock -u 9; exit 0; fi
  if [ $(pgrep -fc "$SIM") -lt $QP ]; then
    node=$((SLOT % 4)); cpus=$(cat /sys/devices/system/node/node$node/cpulist)
    echo "start $(date +%s) $node $0 $1 $2" >> c40/qtimes.log
    OMP_NUM_THREADS=1 timeout 7200 taskset -c $cpus /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect100.py $0 $2 $1/$2.json > /dev/null 2>&1 9>&- &
    pid=$!
    sleep 2
    flock -u 9
    wait $pid
    echo "end $(date +%s) $node $0 $1 $2" >> c40/qtimes.log
    exit 0
  fi
  flock -u 9
  sleep 15
done'
