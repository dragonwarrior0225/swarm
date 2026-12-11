"""Save the wide (feed) frames an agent is shown between T0 and T1 s of a patrol, with the judge's boxes.
  python dump_wide.py AGENT_PY SEED T0 T1 OUT_DIR"""
import sys, json, os
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np, cv2
import harness
import collect123 as C
from swarm.challenge_families.solar_patrol import sensor_noise, coverage
agent_path, seed, t0, t1, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
os.makedirs(out, exist_ok=True)
agent = harness.load_agent(agent_path)
base = agent.act
last = {"v": None, "z": None}
rows = []
class Stop(Exception):
    pass
def act(observation):
    env = C.G.get("env")
    if env is not None:
        ep = env._solar
        if ep.time_s > t1:
            raise Stop()
        if t0 <= ep.time_s:
            view = sensor_noise.shown_view(ep, "feed")
            if view is not None and view is not last["v"]:
                last["v"] = view
                img = observation["thermal"] if view.feed == "thermal" else observation["rgb"]
                img = (np.asarray(img) * 255).round().astype(np.uint8)
                labs = harness._labels(env, ep, view, harness._owners(ep))
                name = "%s_%07.2f_%s.png" % (str(seed)[:8], ep.time_s, view.feed)
                if img.ndim == 3 and img.shape[2] == 3:
                    cv2.imwrite(os.path.join(out, name), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
                else:
                    cv2.imwrite(os.path.join(out, name), img.squeeze())
                st = np.asarray(observation["state"], dtype=float)
                rows.append(dict(name=name, t=round(ep.time_s, 2), feed=view.feed, shape=list(img.shape),
                                 labs=[[l[0], int(l[1])] + [round(float(v), 1) for v in l[2:6]] + [bool(l[6])] for l in labs],
                                 state=[round(float(v), 3) for v in st[:24]]))
            zv = sensor_noise.shown_view(ep, "zoom")
            if zv is not None and zv is not last["z"]:
                last["z"] = zv
                img = (np.asarray(observation["zoom"]) * 255).round().astype(np.uint8)
                labs = harness._labels(env, ep, zv, harness._owners(ep))
                name = "%s_%07.2f_zoom.png" % (str(seed)[:8], ep.time_s)
                cv2.imwrite(os.path.join(out, name), cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if img.ndim == 3 and img.shape[2] == 3 else img.squeeze())
                rows.append(dict(name=name, t=round(ep.time_s, 2), feed="zoom", shape=list(img.shape),
                                 labs=[[l[0], int(l[1])] + [round(float(v), 1) for v in l[2:6]] + [bool(l[6])] for l in labs], state=[]))
    return base(observation)
agent.act = act
try:
    harness.run(agent_path, seed, agent=agent)
except Stop:
    pass
json.dump(rows, open(os.path.join(out, "%s_rows.json" % str(seed)[:8]), "w"))
print("saved", len(rows), "frames to", out)
