"""Fly an agent and save every 7x close-up it reads (PNG) with the judge's boxes and the close-up net's reading. Dev only.
  python dump_zoom.py AGENT_PY SEED OUT_DIR [T1]"""
import sys, json, os, math
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np, cv2
import harness
import collect123 as C
from swarm.challenge_families.solar_patrol import sensor_noise
agent_path, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
t1 = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9
os.makedirs(out, exist_ok=True)
agent = harness.load_agent(agent_path)
rows = []
base = agent._zoom_back
class Stop(Exception):
    pass
def zoom_back(observation, state):
    k, wait = len(agent.zoom_log), agent.zoom_wait
    base(observation, state)
    if len(agent.zoom_log) <= k or wait is None:
        return
    env = C.G.get("env")
    if env is None:
        return
    ep = env._solar
    view = sensor_noise.shown_view(ep, "zoom")
    image = np.asarray(observation["zoom"]); H, W = image.shape[:2]
    labs = harness._labels(env, ep, view, harness._owners(ep)) if view is not None else []
    dets = agent.zoom_net(image)
    im8 = np.clip(np.round(image[:, :, :3] * 255), 0, 255).astype(np.uint8)
    name = f"{ep.time_s:07.2f}"
    cv2.imwrite(f"{out}/{name}.png", im8[:, :, ::-1])
    info = dict(agent.zoom_log[-1])
    rows.append(dict(t=round(ep.time_s, 2), file=name + ".png", mean=round(float(im8.mean()), 1), p=info.get("p"), dog=info.get("dog"), why=info.get("why"),
                     labs=[[l[0], int(l[1])] + [round(float(v), 1) for v in l[2:6]] + [bool(l[6])] for l in labs],
                     dets=[[int(d[0]), round(float(d[1]), 3)] + [round(float(v), 1) for v in d[2:6]] for d in dets if d[1] >= 0.2]))
    if ep.time_s > t1:
        raise Stop()
agent._zoom_back = zoom_back
try:
    harness.run(agent_path, seed, agent=agent)
except Stop:
    pass
json.dump(rows, open(f"{out}/rows.json", "w"))
print("saved", len(rows), "close-ups to", out)
