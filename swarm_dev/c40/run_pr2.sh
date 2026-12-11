#!/bin/sh
# workspace route search: c40/pr2_jobs.txt lines "TAG SEED" -> c40/pr2_TAG/SEED.json (dbg/collect_probe_r.py), P parallel
cd /root/swarm_dev
cat ${2:-c40/pr2_jobs.txt} | xargs -P ${1:-30} -L 1 sh -c 'tag=$0; s=$1; [ -s c40/pr2_$tag/$s.json ] || OMP_NUM_THREADS=1 timeout 1500 /root/swarm/miner_env/bin/python dbg/collect_probe_r.py c40/pr2_$tag/plan.json.txt $s c40/pr2_$tag/$s.json > c40/pr2_$tag/$s.log 2>&1'
echo done
