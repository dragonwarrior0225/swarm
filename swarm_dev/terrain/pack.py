import sys, contextlib, io, numpy as np
sys.path.insert(0, "/root/swarm")
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
T = np.load("/root/swarm_dev/terrain/terrain.npz")
corners = None
for seed in (33658532363207027494837411288431931898, 4021185179556545209879639032495492911, 7):
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
    sm = np.asarray(obs["site_map"], dtype=float); n = int(round(sm[0]))
    c = sm[1:1 + 2 * n].reshape(n, 2) + np.asarray(env._solar.dock_position[:2], dtype=float)
    if corners is None: corners = c
    print(seed, n, "max diff vs first", float(np.abs(c - corners).max()))
    env.close()
np.savez_compressed("/root/swarm_dev/v40/park.npz", H=T["H"].astype(np.float32), x0=float(T["x0"]), y0=float(T["y0"]),
                    res=float(T["res"]), corners=corners.astype(np.float64))
print("saved", corners.shape)
