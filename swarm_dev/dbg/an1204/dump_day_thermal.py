"""Fly an agent by day and, between T0 and T1, force every other feed frame to THERMAL; save those thermal frames (and
the colour frames between them) with the judge's boxes drawn.  Dev only.
  python dump_day_thermal.py AGENT_PY SEED T0 T1 OUT_DIR"""
import sys, json, os
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np, cv2
import harness
import collect123 as C
from swarm.challenge_families.solar_patrol import sensor_noise
agent_path, seed, t0, t1, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
os.makedirs(out, exist_ok=True)
agent = harness.load_agent(agent_path)
THERMAL = type(agent).act.__globals__["THERMAL"]
base = agent.act
last = {"v": None}
rows = []
class Stop(Exception):
    pass
def act(observation):
    env = C.G.get("env")
    action = base(observation)
    if env is None:
        return action
    ep = env._solar
    if ep.time_s > t1:
        raise Stop()
    if t0 <= ep.time_s:
        view = sensor_noise.shown_view(ep, "feed")
        if view is not None and view is not last["v"]:
            last["v"] = view
            labs = harness._labels(env, ep, view, harness._owners(ep))
            if view.feed == "thermal":
                img = np.asarray(observation["thermal"]); img = img[:, :, 0] if img.ndim == 3 else img
                im8 = np.clip(np.round(img * 255), 0, 255).astype(np.uint8)
                raw = im8.copy()
                bgr = cv2.cvtColor(im8, cv2.COLOR_GRAY2BGR)
            else:
                img = np.asarray(observation["rgb"])[:, :, :3]
                bgr = np.clip(np.round(img * 255), 0, 255).astype(np.uint8)[:, :, ::-1].copy(); raw = None
            for l in labs:
                if l[0] == "thief":
                    cv2.rectangle(bgr, (int(l[2]) - 3, int(l[3]) - 3), (int(l[4]) + 3, int(l[5]) + 3), (0, 255, 255), 1)
                    cv2.putText(bgr, str(l[1]), (int(l[2]), max(10, int(l[3]) - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
            name = f"{out}/{ep.time_s:07.2f}_{view.feed}.png"
            cv2.imwrite(name, bgr)
            if raw is not None:
                cv2.imwrite(f"{out}/{ep.time_s:07.2f}_thermal_raw.png", raw)
            rows.append(dict(t=round(ep.time_s, 2), feed=view.feed, labs=[[l[0], int(l[1])] + [round(float(v), 1) for v in l[2:6]] + [bool(l[6])] for l in labs]))
        # ask for thermal on alternate half-seconds inside the window
        action = np.array(action, dtype=np.float32, copy=True)
        action[THERMAL] = 1.0 if int(ep.time_s * 2) % 2 == 0 else 0.0
    return action
agent.act = act
try:
    harness.run(agent_path, seed, agent=agent)
except Stop:
    pass
json.dump(rows, open(f"{out}/rows.json", "w"))
print("saved", len(rows), "frames to", out)
