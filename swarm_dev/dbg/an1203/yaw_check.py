import sys, contextlib, io, collections, math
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
offs = []
for step in range(steps):
    st = np.asarray(obs["state"])
    v = st[4:6]; sp = float(np.hypot(*v))
    if int(round(st[23])) == 2 and sp > 3.0:
        trav = math.degrees(math.atan2(v[0], v[1]))
        offs.append(round(((float(st[3]) - trav + 180) % 360) - 180))
    action = agent.act(obs)
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc: break
c = collections.Counter(int(5 * round(o / 5)) for o in offs)
print("night", bool(env._sun.night), "heading - travel (deg, binned):", sorted(c.items()))
