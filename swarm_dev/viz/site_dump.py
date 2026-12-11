"""Dump one seed's site map (fence, panel tables, buildings) and v100's planned sweeps, dock frame. Dev tool.
  python viz/site_dump.py SEED OUT.json"""
import sys, io, contextlib, json, math, importlib.util
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np
import harness  # noqa: F401  (sets up paths)
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.constants import SIM_DT
seed, out = int(sys.argv[1]), sys.argv[2]
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
sm = np.asarray(obs["site_map"], dtype=np.float64)
spec = importlib.util.spec_from_file_location("v100", "/root/swarm_dev/pkg/v100/drone_agent.py")
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
count = int(round(sm[0])); fence = sm[1:1 + 2 * count].reshape(count, 2)
off = 1 + 2 * 64 + 1 + 2 * 64
rects = {}
for name, start, cap in (("tables", off, 64), ("buildings", off + 1 + 5 * 64, 16)):
    n = min(cap, int(round(sm[start])))
    rects[name] = sm[start + 1:start + 1 + 5 * n].reshape(n, 5).tolist()
first = A.plan_route(fence)
# the second sweep as v100 plans it from where the first one ends
legs = np.diff(first, axis=0); d = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]
base = math.degrees(math.atan2(d[0], d[1])); xy = first[-1]; opts = []
for turn, cost in ((90.0, 0.0), (60.0, 20.0), (120.0, 20.0), (45.0, 35.0), (135.0, 35.0), (0.0, 80.0)):
    lanes = A._lanes(fence, (base + turn) % 180.0)
    for route in (lanes, lanes[::-1]):
        if len(route) and A._legs_clear(fence, route) and A._line_clear(fence, xy, route[0]):
            opts.append((float(np.hypot(*(route[0] - xy))) + cost, route))
second = min(opts, key=lambda o: o[0])[1] if opts else first[::-1]
json.dump(dict(seed=seed, fence=fence.tolist(), tables=rects["tables"], buildings=rects["buildings"],
               first=first.tolist(), second=second.tolist()), open(out, "w"))
print("fence pts", count, "tables", len(rects["tables"]), "buildings", len(rects["buildings"]), "route pts", len(first), len(second))
