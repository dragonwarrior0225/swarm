#!/bin/sh
# The c61c night seeds collected with the night colour frames kept (started after 20:54:00): link them into
# data/c61c_alt (train) and data/c61c_alt_val (every 8th, held out) for a first night-colour detector.
cd /root/swarm_dev
mkdir -p data/c61c_alt data/c61c_alt_val
n=0
for d in $(find data/c61c.locks -mindepth 1 -maxdepth 1 -type d -newermt "2026-11-23 20:54:00" | sort); do
  s=$(basename "$d")
  f="data/c61c/seed_$s.pkl.gz"
  [ -f "$f" ] || continue
  grep -q "\"seed\": $s, \"night\": true" logs/collect_c61c.jsonl || continue
  n=$((n + 1))
  if [ $((n % 8)) -eq 0 ]; then ln -sf "../c61c/seed_$s.pkl.gz" data/c61c_alt_val/; else ln -sf "../c61c/seed_$s.pkl.gz" data/c61c_alt/; fi
done
echo "alt night seeds: $(ls data/c61c_alt | wc -l) train, $(ls data/c61c_alt_val | wc -l) val"
