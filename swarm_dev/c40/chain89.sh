#!/bin/sh
# v89 = v82b + linger after each report (SP_LINGER=1), on fresh3a and fresh3b (paired with f3a_v82b / f3b_v82b).
cd /root/swarm_dev
SP_PLO_N=0.6 SP_LINGER=1 c40/run_collect60.sh /root/swarm_dev/v89/drone_agent.py /root/swarm_dev/c40/f3a_v89a /root/swarm_dev/c40/fresh3a.txt 35 &
SP_PLO_N=0.6 SP_LINGER=1 c40/run_collect60.sh /root/swarm_dev/v89/drone_agent.py /root/swarm_dev/c40/f3b_v89a /root/swarm_dev/c40/fresh3b.txt 35 &
wait
