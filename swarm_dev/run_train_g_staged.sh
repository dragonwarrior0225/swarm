#!/bin/sh
# After the c62 collection ends: zoom_g (from zoom_g0) and thermal_g at once, colour_day_g once memory allows
# (its ~200k colour frames are the largest load), all with train62.py on c61b-d + c62, validated on c62_val.
cd /root/swarm_dev
export PATH=/root/swarm/miner_env/bin:$PATH
until [ -f logs/collect_c62.done ] && ! pgrep -f "collect62.py" >/dev/null; do sleep 30; done
ALL="data/c61b/*.pkl.gz,data/c61c/*.pkl.gz,data/c61d/*.pkl.gz,data/c62/*.pkl.gz"
DAY="data/c61b/*.pkl.gz,data/c61c/*.pkl.gz,data/c62/*.pkl.gz"
V="data/c62_val/*.pkl.gz"
echo "start $(date +%T)" > logs/train_g.start
python train62.py --mode zoom --feed colour --when all --train "$ALL" --val "$V" --neg_keep 0.6 \
  --init models/zoom_g0/best.pt --out models/zoom_g --iters 10000 --lr 6e-4 --workers 12 --load_procs 20 > logs/train_zoom_g.log 2>&1 &
python train62.py --mode wide --feed thermal --when night --train "$ALL" --val "$V" --neg_keep 0.5 \
  --init models/thermal_f/best.pt --out models/thermal_g --iters 8000 --lr 6e-4 --workers 10 --load_procs 20 > logs/train_thermal_g.log 2>&1 &
# the colour day load once both others have loaded and at least 90 GB are free
until grep -q "^train " logs/train_zoom_g.log 2>/dev/null && grep -q "^train " logs/train_thermal_g.log 2>/dev/null \
      && [ "$(free -g | awk '/Mem:/ {print $7}')" -ge 90 ]; do sleep 30; done
echo "day start $(date +%T)" >> logs/train_g.start
python train62.py --mode wide --feed colour --when day --train "$DAY" --val "$V" --neg_keep 0.5 \
  --init models/colour_day_f/best.pt --out models/colour_day_g --iters 8000 --lr 6e-4 --workers 12 --load_procs 20 > logs/train_colour_day_g.log 2>&1 &
wait
echo "training done $(date +%T)" > logs/train_g.done
