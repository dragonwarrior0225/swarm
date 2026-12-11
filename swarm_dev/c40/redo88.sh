#!/bin/sh
# Re-run the 3 f3a_v88a seeds that may have loaded the agent while it was being edited, once they finish.
cd /root/swarm_dev
for s in $(cat c40/v88a_redo.txt); do until [ -s c40/f3a_v88a/$s.json ]; do sleep 10; done; done
mkdir -p c40/f3a_v88a_old && for s in $(cat c40/v88a_redo.txt); do mv c40/f3a_v88a/$s.json c40/f3a_v88a_old/; done
SP_PLO_N=0.6 SP_HOLDVIEW=0 SP_GTRUST=1 SP_GATE_CLOSE=0.25 SP_WATCH=1 c40/run_collect60.sh /root/swarm_dev/v88/drone_agent.py /root/swarm_dev/c40/f3a_v88a /root/swarm_dev/c40/v88a_redo.txt 3
