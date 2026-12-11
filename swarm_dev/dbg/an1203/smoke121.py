import sys, contextlib, io, os, collections
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.utils.env_factory import make_env_with_initial_obs
agent_path, seed, steps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
agent = harness.load_agent(agent_path); agent.reset()
for step in range(steps):
    action = agent.act(obs)
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc: break
log = getattr(agent, "zoom_log", [])
c = collections.Counter()
for x in log:
    for k in ("far_weak", "far_defer", "report", "unsure", "fused"):
        if isinstance(x, dict) and x.get(k): c[k] += 1
print("night", bool(env._sun.night), "steps", step + 1, "zooms", len(log), dict(c), "reports", getattr(agent, "reports", None))
