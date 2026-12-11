"""Each thief's outfit for seeds (scene built, no patrol): python dbg/dress.py OUT_JSON SEED..."""
import sys, json, io, contextlib
sys.path.insert(0, "/root/swarm_dev")
import harness
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
out = {}
for s in sys.argv[2:]:
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = harness.make_env_with_initial_obs(solar_patrol_task(seed=int(s), sim_dt=harness.SIM_DT))
    th = env._solar.theft
    out[s] = [] if th is None else [dict(build=m.thief.dress["build"], garments=m.thief.dress["garments"],
                                         colours=m.thief.dress["colours"], skin=m.thief.dress["skin"], role=m.thief.role) for m in th.men]
    try:
        env.close()
    except Exception:
        pass
json.dump(out, open(sys.argv[1], "w"), default=str)
print(len(out))
