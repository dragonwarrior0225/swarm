#!/bin/sh
# Pause the stage 2 flights (SIGSTOP), measure on a quiet machine, then resume them (SIGCONT, also on any exit).
cd /root/swarm_dev
ps -eo pid,cmd | awk '/[m]iner_env\/bin\/python .*dbg\/collect202\.py/ {print $1}' > c40/time223b/paused.pids
resume() { xargs -r kill -CONT < c40/time223b/paused.pids 2>/dev/null; echo "$(date -u +'%F %T UTC') workspace-86: resumed $(wc -l < c40/time223b/paused.pids) stage 2 flights" >> c40/k223_actions.log; }
trap resume EXIT INT TERM HUP
echo "$(date -u +'%F %T UTC') workspace-86: paused $(wc -l < c40/time223b/paused.pids) stage 2 flights (SIGSTOP) for a quiet-machine speed-factor measurement + v215 timing (c40/time223b.sh)" >> c40/k223_actions.log
xargs -r kill -STOP < c40/time223b/paused.pids
sleep 5
S1=192823870098696947022844484723156115325
S2=100994987826164667011803285747529690835
OMP_NUM_THREADS=2 taskset -c 0,1 /root/swarm/miner_env/bin/python dbg/time_baseline.py /root/swarm_dev/calib/baseline > c40/time223b/baseline_a.log 2>&1 &
OMP_NUM_THREADS=2 taskset -c 2,3 /root/swarm/miner_env/bin/python dbg/time_baseline.py /root/swarm_dev/calib/baseline > c40/time223b/baseline_b.log 2>&1 &
OMP_NUM_THREADS=2 taskset -c 4,5 /root/swarm/miner_env/bin/python dbg/time_agent.py v215/drone_agent.py $S1 1.0 c40/time223b/v215_$S1.json > c40/time223b/v215_$S1.log 2>&1 &
OMP_NUM_THREADS=2 taskset -c 6,7 /root/swarm/miner_env/bin/python dbg/time_agent.py v215/drone_agent.py $S2 1.0 c40/time223b/v215_$S2.json > c40/time223b/v215_$S2.log 2>&1 &
OMP_NUM_THREADS=2 taskset -c 8,9 /root/swarm/miner_env/bin/python dbg/time_agent.py v223/drone_agent.py $S1 1.0 c40/time223b/v223_$S1.json > c40/time223b/v223_$S1.log 2>&1 &
wait
echo done > c40/time223b/done
