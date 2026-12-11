import sys, contextlib, io, numpy as np
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
T = np.load("/root/swarm_dev/terrain/terrain.npz")
H, x0, y0, res, fence_w = T["H"], float(T["x0"]), float(T["y0"]), float(T["res"]), T["fence"]
def h_at(x, y):
    fx, fy = (x - x0) / res, (y - y0) / res
    i, j = int(np.floor(fx)), int(np.floor(fy)); ax, ay = fx - i, fy - j
    return float((1-ax)*(1-ay)*H[j, i] + ax*(1-ay)*H[j, i+1] + (1-ax)*ay*H[j+1, i] + ax*ay*H[j+1, i+1])
import pybullet as p
for seed in [int(s) for s in sys.argv[1:]]:
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
    ep = env._solar
    sm = np.asarray(obs["site_map"], dtype=float)
    n = int(round(sm[0])); fs = sm[1:1+2*n].reshape(n, 2)
    # match: same order? offset per corner
    off = fence_w[:n] - fs if len(fence_w) == n else None
    dock = np.asarray(ep.dock_position, dtype=float)
    print("seed", seed, "fence corners site", n, "world", len(fence_w))
    if off is not None:
        print("  offset mean", off.mean(0).round(3), "spread", off.std(0).round(4), "dock xy", dock[:2].round(3))
    else:
        # nearest-neighbour offset
        d = fs + dock[:2]
        nn = [np.min(np.hypot(*(fence_w - q).T)) for q in d]
        print("  site+dock vs world fence nn err max", round(max(nn), 3))
    print("  dock z", round(dock[2], 3), "ground at dock", round(h_at(*dock[:2]), 3), "pad", round(dock[2] - h_at(*dock[:2]), 3))
    # random ground checks: ray test vs terrain at a few points
    errs = []
    for q in np.random.default_rng(0).uniform(fence_w.min(0), fence_w.max(0), size=(200, 2)):
        hit = p.rayTest([q[0], q[1], 500], [q[0], q[1], -500], physicsClientId=env.CLIENT)[0]
        if hit[0] in ep.terrain_uids:
            errs.append(hit[3][2] - h_at(*q))
    errs = np.abs(errs); print("  terrain check n", len(errs), "max err", round(errs.max(), 3), "p90", round(np.percentile(errs, 90), 3))
    env.close()
