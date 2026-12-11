#!/bin/sh
# print interim comparisons of the running variants
cd /root/swarm_dev
date -u
python3 c40/cmp_night.py night f5_v100 f5_v107n f5_v109n f5_v110n 2>/dev/null
python3 c40/cmp_night.py night f5_v100 f5_v109bn 2>/dev/null | tail -2
python3 c40/cmp_night.py day f5_v100 f5_v111d 2>/dev/null
