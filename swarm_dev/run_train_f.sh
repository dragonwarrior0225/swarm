#!/bin/sh
# Once the crew-heavy 6.1 collection (c61c, 800 seeds) is complete, train the three detectors on c61b + c61c
# (1400 seeds), each warm-started from its e checkpoint, validated on the 40 held-out seeds in data/c61b_val.
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
total=$(grep -c . c61c_seeds.txt)
while :; do
  done_n=$(cat logs/collect_c61c.jsonl 2>/dev/null | wc -l)
  fail_n=$(cat logs/collect_c61c.err 2>/dev/null | wc -l)
  # only this batch's collectors: the night batch c61d starts as soon as c61c ends
  if [ $((done_n + fail_n)) -ge "$total" ] && ! pgrep -f "[c]ollect61.py [0-9]* data/c61c " >/dev/null; then break; fi
  sleep 30
done
echo "collection complete $(date +%T): $done_n ok, $fail_n failed" > logs/train_f.start
T="data/c61b/*.pkl.gz,data/c61c/*.pkl.gz"; V="data/c61b_val/*.pkl.gz"
python train_gpu.py --mode zoom --feed colour --when all --train "$T" --val "$V" --neg_keep 0.6 \
  --init models/zoom_e/best.pt --out models/zoom_f --iters 8000 --workers 24 --load_procs 32 > logs/train_zoom_f.log 2>&1 &
python train_gpu.py --mode wide --feed colour --when day --train "$T" --val "$V" --neg_keep 0.5 \
  --init models/colour_day_e/best.pt --out models/colour_day_f --iters 8000 --workers 24 --load_procs 32 > logs/train_colour_day_f.log 2>&1 &
python train_gpu.py --mode wide --feed thermal --when night --train "$T" --val "$V" --neg_keep 0.5 \
  --init models/thermal_e/best.pt --out models/thermal_f --iters 8000 --workers 20 --load_procs 32 > logs/train_thermal_f.log 2>&1 &
wait
echo "training done $(date +%T)" > logs/train_f.done
