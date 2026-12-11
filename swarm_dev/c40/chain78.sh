#!/bin/sh
# v76 on the 742 untouched theft seeds of fresh3 (the honest yardstick from here on): the first half as soon as the
# v77 night run is done, the second half once the tr4 crop collection is done.
cd /root/swarm_dev
until [ -d c40/n5_v77 ] && [ "$(pgrep -fc 'collect60.py /root/swarm_dev/v77/')" -eq 0 ] && [ "$(ls c40/n5_v77 | wc -l)" -ge 250 ]; do sleep 30; done
c40/run_collect60.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/c40/f3_v76 /root/swarm_dev/c40/fresh3a.txt 34 &
until [ "$(pgrep -fc 'c40/chain77.s[h]')" -eq 0 ]; do sleep 30; done
c40/run_collect60.sh /root/swarm_dev/v76/drone_agent.py /root/swarm_dev/c40/f3_v76 /root/swarm_dev/c40/fresh3b.txt 36 &
wait
