#!/bin/sh
# v89b: longer linger; v89c: linger + day fence watch + watch-crew rule. Both on fresh3 (742 = fresh3a + fresh3b), paired with v82b / v89a.
cd /root/swarm_dev
B="SP_PLO_N=0.6 SP_LINGER=1 SP_LINGER_S=45 SP_LINGER_MAX=70 SP_LINGER_TOTAL=180 SP_LINGER_MIN=10"
C="SP_PLO_N=0.6 SP_LINGER=1 SP_WATCH=1 SP_WNIGHT=0 SP_WCREW=1"
env $B c40/run_collect60.sh /root/swarm_dev/v89/drone_agent.py /root/swarm_dev/c40/f3a_v89b /root/swarm_dev/c40/fresh3a.txt 16 &
env $B c40/run_collect60.sh /root/swarm_dev/v89/drone_agent.py /root/swarm_dev/c40/f3b_v89b /root/swarm_dev/c40/fresh3b.txt 16 &
env $C c40/run_collect60.sh /root/swarm_dev/v89/drone_agent.py /root/swarm_dev/c40/f3a_v89c /root/swarm_dev/c40/fresh3a.txt 16 &
env $C c40/run_collect60.sh /root/swarm_dev/v89/drone_agent.py /root/swarm_dev/c40/f3b_v89c /root/swarm_dev/c40/fresh3b.txt 16 &
wait
