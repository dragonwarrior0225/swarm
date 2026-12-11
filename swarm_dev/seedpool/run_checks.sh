#!/bin/sh
# Judge seeds with the 6.1 reference pilot (the validator's seed check), 40 seeds per process, P processes.
cd /root/swarm
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
D=$(ls -d ~/.cache/swarm/seed_checks/*-c16)
for s in $(cat "$1"); do [ -f "$D/$s.json" ] || echo $s; done | xargs -n 20 -P "$2" nice -n 5 /root/swarm/miner_env/bin/python -m swarm.challenge_families.solar_patrol.reference_pilot
echo "done $(date)" > "$1.checked"
