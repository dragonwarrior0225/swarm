import sys, contextlib, io, collections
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
last_age = None; C = collections.Counter(); seq = []
for step in range(steps):
    st = np.asarray(obs["state"]); age = float(st[25])
    if last_age is not None and age < last_age - 1e-6 and int(round(st[23])) == 2:
        C[(int(round(st[24])), round(float(st[8])))] += 1
        if len(seq) < 16: seq.append((int(round(st[24])), round(float(st[8]), 1)))
    last_age = age
    action = agent.act(obs)
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc: break
print("night", bool(env._sun.night), "day attr", agent.day, "frames (feed, tilt):", dict(C)); print(seq)
