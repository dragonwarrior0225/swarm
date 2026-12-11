#!/bin/sh
# Once the 6.1 collection (c61b, 600 seeds) is complete, train the three detectors on it at once on the GPU,
# each warm-started from the checkpoint v12 ships, validated on the 40 held-out seeds in data/c61b_val.
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
total=$(wc -w < c61b_seeds.txt)
while :; do
  done_n=$(cat logs/collect_c61b.jsonl 2>/dev/null | wc -l)
  fail_n=$(cat logs/collect_c61b.err 2>/dev/null | wc -l)
  if [ $((done_n + fail_n)) -ge "$total" ] && ! pgrep -f "collect61.py" >/dev/null; then break; fi
  sleep 30
done
echo "collection complete $(date +%T): $done_n ok, $fail_n failed" > logs/train_e.start
T="data/c61b/*.pkl.gz"; V="data/c61b_val/*.pkl.gz"
python train_gpu.py --mode zoom --feed colour --when all --train "$T" --val "$V" --neg_keep 0.6 \
  --init models/zoom_d/best.pt --out models/zoom_e --iters 5000 --workers 32 --load_procs 32 > logs/train_zoom_e.log 2>&1 &
python train_gpu.py --mode wide --feed colour --when day --train "$T" --val "$V" --neg_keep 0.5 \
  --init models/colour_day_d/best.pt --out models/colour_day_e --iters 5000 --workers 32 --load_procs 32 > logs/train_colour_day_e.log 2>&1 &
python train_gpu.py --mode wide --feed thermal --when night --train "$T" --val "$V" --neg_keep 0.5 \
  --init models/thermal_c/best.pt --out models/thermal_e --iters 5000 --workers 24 --load_procs 32 > logs/train_thermal_e.log 2>&1 &
wait
echo "training done $(date +%T)" > logs/train_e.done
