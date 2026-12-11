#!/bin/sh
# Confirmation of v92 (entry re-zoom) on new seeds: v91 on all of fresh4, then v92 on the fresh4 seeds with a deferral.
cd /root/swarm_dev
SP_PLO_N=0.6 SP_LINGER=1 c40/run_collect60.sh /root/swarm_dev/v91/drone_agent.py /root/swarm_dev/c40/f4_v91 /root/swarm_dev/c40/fresh4.txt 66
python3 - <<'PY'
import json,glob
S=[str(json.load(open(f))["seed"]) for f in glob.glob("/root/swarm_dev/c40/f4_v91/*.json") if any(x.get("deferred") for x in json.load(open(f))["reads"])]
open("/root/swarm_dev/c40/f4_defer.txt","w").write("\n".join(S)+"\n")
PY
SP_PLO_N=0.6 SP_LINGER=1 SP_DEFER_ENTRY=1 c40/run_collect60.sh /root/swarm_dev/v92/drone_agent.py /root/swarm_dev/c40/f4d_v92 /root/swarm_dev/c40/f4_defer.txt 66
