#!/bin/bash
# final119.sh : fresh5 x5 for v100 vs v119 (= v100 day + v119 night), rebuilt from scratch each run
S=/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad
cd /root/swarm_dev
rm -rf $S/m119t $S/m119e
python3 c40/merge_dn.py $S/m119t c40/f5_v100 c40/f5_v119n
python3 c40/merge_dn.py $S/m119e c40/f5e_v100 c40/f5e_v119n
python3 c40/final_score.py v100 c40/f5_v100 c40/f5e_v100 v119 $S/m119t $S/m119e
