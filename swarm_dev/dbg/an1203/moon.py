"""Moon light of night seeds vs how well the night colour net sees men there.  python moon.py N"""
import sys, json, glob, io, contextlib, time
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from harness import make_env_with_initial_obs, solar_patrol_task, SIM_DT
from swarm.challenge_families.solar_patrol import camera
N = int(sys.argv[1])
rows = []
for D in ("fn_v119", "a133n", "f5_v133n", "f6_v133n"):
    for f in sorted(glob.glob(f"/root/swarm_dev/c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        nc = [m for w in r["wide"] if w["net"] == "ncol" for m in w["men"] if m[3] and max(m[1], m[2]) >= 20]
        if len(nc) < 8: continue
        rows.append((int(r["seed"]), sum(1 for m in nc if m[5] == 0 and m[6] >= 0.5) / len(nc), len(nc), r["missed"]))
rows = rows[::max(1, len(rows) // N)][:N]
out = []
for seed, share, n, missed in rows:
    t0 = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
    sun = env._sun
    lux = camera.moon_lux(sun)
    out.append((round(lux, 4), round(share, 2), n, missed, round(float(sun.diffuse), 3), round(float(sun.direction[2]), 3), str(seed)[:8]))
    try: env.close()
    except Exception: pass
    print(out[-1], round(time.time() - t0, 1), flush=True)
out.sort()
json.dump(out, open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/moon.json", "w"))
