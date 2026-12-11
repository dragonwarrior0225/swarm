#!/bin/sh
# run_queue4.sh QUEUE P : as run_queue3.sh, but each line is "AGENT_PY OUT_DIR SEED [COLLECTOR]" (COLLECTOR a script in
# dbg/, default collect100.py), and the P limit counts sims of every collector (dbg/collect*.py) from any queue.
#  - skip a seed whose OUT_DIR/SEED.json exists or that is already being simulated into OUT_DIR;
#  - slots are claimed under a lock (c40/.qlock), held until the new sim is visible, so waiting jobs cannot overshoot;
#  - taskset to NUMA node SLOT % 4; timeout 7200 s; start/end per seed in c40/qtimes.log.
q=$1; P=$2
cd /root/swarm_dev
export SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 QP=$P
awk '{print $2}' $q | sort -u | xargs mkdir -p
cat $q | xargs -P $P -L 1 --process-slot-var=SLOT sh -c '
ANY="^/root/swarm/miner_env/bin/python /root/swarm_dev/dbg/collect"
col=${3:-collect100.py}
[ -s $1/$2.json ] && exit 0
exec 9> /root/swarm_dev/c40/.qlock
while :; do
  flock 9
  if [ -s $1/$2.json ] || pgrep -f "$ANY[0-9a-z_]*.py $0 $2 $1/" > /dev/null; then flock -u 9; exit 0; fi
  if [ $(pgrep -fc "$ANY") -lt $QP ]; then
    node=$((SLOT % 4)); cpus=$(cat /sys/devices/system/node/node$node/cpulist)
    echo "start $(date +%s) $node $0 $1 $2" >> c40/qtimes.log
    OMP_NUM_THREADS=1 timeout 7200 taskset -c $cpus /root/swarm/miner_env/bin/python /root/swarm_dev/dbg/$col $0 $2 $1/$2.json > /dev/null 2>&1 9>&- &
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
