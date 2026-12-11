#!/bin/sh
# After the fresh-seed confirmation queues (queue_fd151, queue_fb151) end: v151 with the dark mode forced on EVERY night
# (SP_DARK_LEVEL=9) on the dim dev seeds and a sample of moonlit dev seeds -> c40/al_v151 (development, not a ship test).
cd /root/swarm_dev
until [ "$(ps -eo args | awk '$1=="sh" && $2 ~ /run_queue4/ && $3 ~ /queue_f[db]151/' | wc -l)" -eq 0 ]; do sleep 30; done
SP_DARK_LEVEL=9 sh c40/run_queue4.sh c40/queue_al151.txt 90 > c40/queue_al151.log 2>&1
