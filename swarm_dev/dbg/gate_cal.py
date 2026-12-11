"""Gate calibration (dev): fly a night-patrol agent with the darkness gate for the first 24 s and print what it measured
beside the seed's moon light.   SP_N_GATE=9 python dbg/gate_cal.py AGENT_PY SEED"""
import json, os, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
os.environ.setdefault("SP_N_GATE", "9")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import camera, park, wind
agent_path, seed = sys.argv[1], int(sys.argv[2])
agent = harness.load_agent(agent_path)
res = harness.run(agent_path, seed, agent=agent, max_decisions=240)
sun = wind.seeded_sun(seed, park.NIGHT_SHARE)
night = getattr(agent, "night", None)
st = list(getattr(night, "gate_stats", [])) if night is not None else []
gl = [e for e in getattr(night, "log", []) if e.get("what") == "gate"] if night is not None else []
print(json.dumps(dict(seed=str(seed), night=bool(sun.night), lux=round(float(camera.moon_lux(sun)), 5) if sun.night else None,
                      n=len(st), level=round(float(np.median(st)), 4) if st else None, stats=[round(v, 4) for v in st],
                      t=gl[0]["t"] if gl else None, mode=getattr(agent, "mode", None))))
