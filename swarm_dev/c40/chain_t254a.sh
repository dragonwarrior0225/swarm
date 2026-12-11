#!/bin/sh
# start the v254 crew trial (same 80 seeds as t253a) once the far-frame generation has freed its cores
cd /root/swarm_dev
until [ -f data/gendf.done ]; do sleep 30; done
sh c40/run_c202m.sh c40/jobs_t254a.txt 12
