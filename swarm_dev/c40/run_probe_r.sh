#!/bin/sh
# workspace-ac route test: 4 plans x c40/probe_seeds.txt with dbg/collect_probe_r.py, 60 in parallel
cd /root/swarm_dev
B='"takeoff_s":0,"speed":5,"height":17,"weave":0,"lens":"thermal"'
echo "v100|{\"route\":\"v100\",\"tilt\":-45,$B}" > c40/probe_r_plans.txt
echo "A3|{\"route\":\"rings\",\"insets\":[7,19,7],\"dir\":1,\"tilt\":-45,$B}" >> c40/probe_r_plans.txt
echo "A3t30|{\"route\":\"rings\",\"insets\":[7,19,7],\"dir\":1,\"tilt\":-30,$B}" >> c40/probe_r_plans.txt
echo "B3|{\"route\":\"rings\",\"insets\":[7,19,7],\"dir\":-1,\"tilt\":-45,$B}" >> c40/probe_r_plans.txt
: > c40/probe_r_jobs.txt
while IFS='|' read tag plan; do
  mkdir -p c40/probe_r_$tag
  echo "$plan" > c40/probe_r_$tag/plan.json.txt
  for s in $(cat c40/probe_seeds.txt); do echo "$tag $s" >> c40/probe_r_jobs.txt; done
done < c40/probe_r_plans.txt
shuf --random-source=<(yes) c40/probe_r_jobs.txt 2>/dev/null > c40/probe_r_jobs_shuf.txt || cp c40/probe_r_jobs.txt c40/probe_r_jobs_shuf.txt
cat c40/probe_r_jobs_shuf.txt | xargs -P 60 -L 1 sh -c 'tag=$0; s=$1; [ -s c40/probe_r_$tag/$s.json ] || OMP_NUM_THREADS=1 timeout 1200 /root/swarm/miner_env/bin/python dbg/collect_probe_r.py "$(cat c40/probe_r_$tag/plan.json.txt)" $s c40/probe_r_$tag/$s.json > /dev/null 2>&1'
echo done
