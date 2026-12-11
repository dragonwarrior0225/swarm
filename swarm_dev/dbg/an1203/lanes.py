import sys, contextlib, io, json, glob, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.utils.env_factory import make_env_with_initial_obs
seed = int(open("/root/swarm_dev/c40/fresh5_night.txt").read().split()[0])
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
agent = harness.load_agent("/root/swarm_dev/v100/drone_agent.py"); agent.reset()
route = agent._read_route(obs["site_map"])
legs = np.diff(route, axis=0); L = np.hypot(legs[:, 0], legs[:, 1])
print("route points", len(route), "long legs:", [(round(float(math.degrees(math.atan2(l[0], l[1]))) % 180, 1), round(float(n), 1)) for l, n in zip(legs, L) if n > 30][:12])
np.save("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/route.npy", route)
