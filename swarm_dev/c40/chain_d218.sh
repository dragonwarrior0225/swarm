#!/bin/sh
# dev flights of v218 (joint tracker + co-visibility memory + entry re-arm): h1 night theft seeds with the stand-off
# patrol on every night, then the h3 dark seeds with the darkness gate as in v215
cd /root/swarm_dev
SP_N_TRK=1 SP_N_COVIS=1 SP_N_REARM=1 SP_N_GATE=0 sh c40/run_c202m.sh c40/jobs_d218_h1.txt 88
SP_N_TRK=1 SP_N_COVIS=1 SP_N_REARM=1 sh c40/run_c202m.sh c40/jobs_d218_h3.txt 88
echo done > c40/chain_d218.done
