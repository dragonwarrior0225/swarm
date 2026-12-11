import sys, time, numpy as np
sys.path.insert(0, "/root/swarm")
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import theft, decoys
t=time.time()
env, obs = make_env_with_initial_obs(solar_patrol_task(seed=216832, sim_dt=SIM_DT))
print("build", time.time()-t, type(obs), obs.keys() if isinstance(obs, dict) else getattr(obs,'shape',None))
for k,v in obs.items(): print(k, np.asarray(v).shape, np.asarray(v).dtype)
ep = env._solar
print("threats", ep.outcome.threats, "night", env._sun.night)
print("thieves", theft.bodies(ep)); print("decoys", decoys.bodies(ep))
print([a for a in dir(ep) if not a.startswith('_')])
