#!/bin/sh
# Final check on the untouched fresh3b: shipped v82b vs v88d (v85a settings + day-only fence watch), then v88d on the
# empty seeds; plus 6 f3a seeds to confirm v88d reproduces v88c by day and v85a by night.
cd /root/swarm_dev
c40/run_collect60.sh /root/swarm_dev/pkg/v82b/drone_agent.py /root/swarm_dev/c40/f3b_v82b /root/swarm_dev/c40/fresh3b.txt 34 &
SP_PLO_N=0.6 SP_HOLDVIEW=0 SP_GTRUST=1 SP_GATE_CLOSE=0.25 SP_WATCH=1 SP_WNIGHT=0 c40/run_collect60.sh /root/swarm_dev/v88d/drone_agent.py /root/swarm_dev/c40/chk_v88d /root/swarm_dev/c40/v88d_check.txt 6 &
SP_PLO_N=0.6 SP_HOLDVIEW=0 SP_GTRUST=1 SP_GATE_CLOSE=0.25 SP_WATCH=1 SP_WNIGHT=0 c40/run_collect60.sh /root/swarm_dev/v88d/drone_agent.py /root/swarm_dev/c40/f3b_v88d /root/swarm_dev/c40/fresh3b.txt 34
SP_PLO_N=0.6 SP_HOLDVIEW=0 SP_GTRUST=1 SP_GATE_CLOSE=0.25 SP_WATCH=1 SP_WNIGHT=0 c40/run_collect60.sh /root/swarm_dev/v88d/drone_agent.py /root/swarm_dev/c40/em_v88d /root/swarm_dev/c40/empty100.txt 34
wait
