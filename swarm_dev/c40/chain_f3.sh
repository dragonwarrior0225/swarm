#!/bin/sh
# Confirmation on the untouched fresh3a (371 theft seeds): v76 baseline once the v82 screens are done (36 at once),
# then the candidate named in c40/f3_candidate.txt (agent dir and env, e.g. "v84 SP_PLO_N=0.6") once the v84 screens are done.
cd /root/swarm_dev
until [ "$(ls c40/sc_v82a | wc -l)" -ge 200 ] && [ "$(ls c40/sc_v82b | wc -l)" -ge 200 ]; do sleep 30; done
c40/run_collect60.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/c40/f3a_v76 /root/swarm_dev/c40/fresh3a.txt 36 &
until [ "$(ls c40/sc_v84a | wc -l)" -ge 200 ] && [ "$(ls c40/sc_v84b | wc -l)" -ge 200 ] && [ -s c40/f3_candidate.txt ]; do sleep 30; done
set -- $(cat c40/f3_candidate.txt)
agent=$1; shift
env "$@" c40/run_collect60.sh /root/swarm_dev/$agent/drone_agent.py /root/swarm_dev/c40/f3a_$agent /root/swarm_dev/c40/fresh3a.txt 36
wait
