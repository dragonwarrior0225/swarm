#!/bin/sh
# v91 = v90c (v89a + flight-limit guard) + attr_g int8 garment net, on fresh3a + fresh3b, paired with f3*_v89a.
cd /root/swarm_dev
SP_PLO_N=0.6 SP_LINGER=1 c40/run_collect60.sh /root/swarm_dev/v91/drone_agent.py /root/swarm_dev/c40/f3a_v91 /root/swarm_dev/c40/fresh3a.txt 15 &
SP_PLO_N=0.6 SP_LINGER=1 c40/run_collect60.sh /root/swarm_dev/v91/drone_agent.py /root/swarm_dev/c40/f3b_v91 /root/swarm_dev/c40/fresh3b.txt 15 &
wait
