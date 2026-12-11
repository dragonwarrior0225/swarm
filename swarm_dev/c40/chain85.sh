#!/bin/sh
# v85 screens on fresh3a (paired with f3a_v76 / f3a_v82b), each started when 36 sim slots free up.
# a: views only from the report and the reporting track's gathers; b: held views kept, gathers trusted only on the
# reporting track and only under d 0.5. Both with the night floor 0.6 (as the v82b candidate).
cd /root/swarm_dev
until [ "$(ls c40/f3a_v82b | wc -l)" -ge 371 ]; do sleep 30; done
SP_PLO_N=0.6 SP_HOLDVIEW=0 SP_GTRUST=1 SP_GATE_CLOSE=0.25 c40/run_collect60.sh /root/swarm_dev/v85/drone_agent.py /root/swarm_dev/c40/f3a_v85a /root/swarm_dev/c40/fresh3a.txt 36 &
until [ "$(ls c40/em_v82b | wc -l)" -ge 100 ]; do sleep 30; done
SP_PLO_N=0.6 SP_GTRUST=1 SP_GKEEP=0.5 SP_GATE_CLOSE=0.25 c40/run_collect60.sh /root/swarm_dev/v85/drone_agent.py /root/swarm_dev/c40/f3a_v85b /root/swarm_dev/c40/fresh3a.txt 36 &
wait
