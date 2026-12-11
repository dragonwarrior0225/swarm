#!/bin/sh
# When the v63 night run is done, start v66 on the same night seeds; when the v62 day wave is done, stop it from
# starting more seeds, let the ones in flight finish, then run v67 on the night seeds and v66 on 80 day seeds.
cd /root/swarm_dev
( until [ "$(ls c40/n5_v63 | wc -l)" -ge 60 ]; do sleep 10; done
  c40/run_collect64.sh /root/swarm_dev/v66/drone_agent.py /root/swarm_dev/c40/n5_v66 /root/swarm_dev/c40/night60.txt 22 ) &
( until [ "$(ls c40/d5_v62 | wc -l)" -ge 78 ]; do sleep 10; done
  pkill -f "xargs -P 40 .*d5_v62"
  until [ "$(pgrep -fc 'collect60h.py .*d5_v62')" -eq 0 ]; do sleep 10; done
  c40/run_collect64.sh /root/swarm_dev/v67/drone_agent.py /root/swarm_dev/c40/n5_v67 /root/swarm_dev/c40/night60.txt 22 &
  c40/run_collect64.sh /root/swarm_dev/v66/drone_agent.py /root/swarm_dev/c40/d5_v66 /root/swarm_dev/c40/day80.txt 20 &
  wait ) &
wait
