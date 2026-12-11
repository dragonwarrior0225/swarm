#!/bin/sh
# Train the g detectors with train62.py (hard-example mining, crop-edge ignore, agent-style validation; the look
# network trains apart, reid62.py -> models/reid_d), on every 6.1 seed recorded (c61b, c61c, c61d) plus the
# seed-checked 6.2 collection (c62),
# validated on the 60 held-out seed-checked seeds of c62_val. Each detector is warm-started from its best so far and
# fine-tuned at a third of the old peak learning rate: at 2e-3 the f runs spent 5,500 of 8,000 steps recovering.
#   sh run_train_g.sh ZOOM_INIT
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
ZI=${1:-models/zoom_f/best.pt}
ALL="data/c61b/*.pkl.gz,data/c61c/*.pkl.gz,data/c61d/*.pkl.gz,data/c62/*.pkl.gz"
DAY="data/c61b/*.pkl.gz,data/c61c/*.pkl.gz,data/c62/*.pkl.gz"
V="data/c62_val/*.pkl.gz"
echo "start $(date +%T)" > logs/train_g.start
python train62.py --mode zoom --feed colour --when all --train "$ALL" --val "$V" --neg_keep 0.6 \
  --init "$ZI" --out models/zoom_g --iters 10000 --lr 6e-4 --workers 12 --load_procs 24 > logs/train_zoom_g.log 2>&1 &
python train62.py --mode wide --feed colour --when day --train "$DAY" --val "$V" --neg_keep 0.5 \
  --init models/colour_day_f/best.pt --out models/colour_day_g --iters 8000 --lr 6e-4 --workers 12 --load_procs 24 > logs/train_colour_day_g.log 2>&1 &
python train62.py --mode wide --feed thermal --when night --train "$ALL" --val "$V" --neg_keep 0.5 \
  --init models/thermal_f/best.pt --out models/thermal_g --iters 8000 --lr 6e-4 --workers 10 --load_procs 24 > logs/train_thermal_g.log 2>&1 &
wait
echo "training done $(date +%T)" > logs/train_g.done
