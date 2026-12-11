#!/bin/sh
# After the big2 collection: retrain zoom, then day colour + night thermal wide detectors, warm-started.
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH DET_PNG=1
while pgrep -f "collect_zoom.py" >/dev/null || pgrep -f "run_collect2" >/dev/null; do sleep 30; done
VAL=$(seq -s, 110280 110299)
python train_zoom.py --feed colour --train "data/zoom/*.pkl.gz,data/zoom_day3/*.pkl.gz,data/big/*.pkl.gz,data/big2/*.pkl.gz" \
  --val_seeds "$VAL" --neg_keep 0.6 --init models/zoom_c/best.pt --iters 5000 --threads 8 --out models/zoom_d > logs/train_zoom_d.log 2>&1
python train.py --feed colour --when day --train "data/train/*.pkl.gz,data/big/*.pkl.gz,data/big2/*.pkl.gz" --val "data/val/*.pkl.gz" \
  --neg_keep 0.5 --init models/colour_day_c/best.pt --iters 4000 --threads 4 --out models/colour_day_d > logs/train_colour_day_d.log 2>&1 &
python train.py --feed thermal --when night --train "data/train/*.pkl.gz,data/big/*.pkl.gz,data/big2/*.pkl.gz" --val "data/val/*.pkl.gz" \
  --neg_keep 0.5 --init models/thermal_c/best.pt --iters 4000 --threads 4 --out models/thermal_d > logs/train_thermal_d.log 2>&1 &
wait
echo done > logs/train_d.done
