"""Outfits of a seed's thieves (dev only): builds the world, reads each man's dress, no patrol flown.
  python dbg/outfits.py OUT_JSON SEED [SEED ...]      (appends {seed: [dress per man]} to OUT_JSON, one JSON per line)"""
import sys, json, io, contextlib
sys.path.insert(0, "/root/swarm_dev")
import harness
from swarm.constants import SIM_DT

out = sys.argv[1]
for seed in sys.argv[2:]:
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            env, obs = harness.make_env_with_initial_obs(harness.solar_patrol_task(seed=int(seed), sim_dt=SIM_DT))
        ep = env._solar
        men = []
        if ep.theft is not None:
            for k, man in enumerate(ep.theft.men):
                d = man.thief.dress
                men.append(dict(man=k, role=man.thief.role, build=str(d.get("build")), garments=list(d.get("garments", [])),
                                colours={str(a): [round(float(v), 3) for v in b] for a, b in d.get("colours", {}).items()},
                                skin=[round(float(v), 3) for v in d.get("skin", [])] if not isinstance(d.get("skin"), str) else d.get("skin"),
                                reaction=man.thief.reaction, style=getattr(ep.theft.story, "style", None)))
        with open(out, "a") as fh:
            fh.write(json.dumps({"seed": str(seed), "men": men, "night": bool(env._sun.night)}) + "\n")
        try:
            env.close()
        except Exception:
            pass
    except Exception as e:  # noqa: BLE001
        print("fail", seed, repr(e)[:200], file=sys.stderr)
