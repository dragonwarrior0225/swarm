#!/bin/sh
# after the v208 baseline on N1: v209 on N1 + the 50 seeds of t206 (one directory, c40/n1_v209)
cd /root/swarm_dev
until grep -q done c40/n1_v208/log.txt 2>/dev/null; do sleep 30; done
sh c40/run_c202.sh /root/swarm_dev/v209 c40/n1_v209 c40/devN1_t206_seeds.txt 88
