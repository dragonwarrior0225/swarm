"""Replay an agent on a seed and save the 7x crop of every confirmed close-up with who it truly was and what the
agent decided (development only).  python dbg/dump_id.py AGENT_PY SEED OUT_NPZ"""
import json, math, sys
sys.path.insert(0, "/root/swarm_dev")
import numpy as np, cv2
import harness
from swarm.challenge_families.solar_patrol import sensor_noise
G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab
agent_path, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
agent = harness.load_agent(agent_path)
crops, wide, meta = [], [], []
base = agent._zoom_back
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
def zoom_back(observation, state):
    n0 = len(agent.zoom_log)
    base(observation, state)
    if len(agent.zoom_log) <= n0:
        return
    info = agent.zoom_log[-1]
    bx = info.get("box")
    if not bx or info.get("p", 0) < 0.45:
        return
    env = G["env"]; ep = env._solar
    view = sensor_noise.shown_view(ep, "zoom")
    img = (np.asarray(observation["zoom"]) * 255).round().clip(0, 255).astype(np.uint8)
    labs = harness._labels(env, ep, view, harness._owners(ep)) if view is not None else []
    best = max(((iou(bx, l[2:6]), l) for l in labs if l[0] == "thief"), default=(0, None), key=lambda z: z[0])
    who = int(best[1][1]) if best[1] is not None and best[0] >= 0.5 else None
    L, T, R, B = max(0, int(bx[0])), max(0, int(bx[1])), min(640, int(bx[2])), min(480, int(bx[3]))
    if R - L < 4 or B - T < 8:
        return
    crops.append(cv2.resize(img[T:B, L:R], (64, 128), interpolation=cv2.INTER_AREA))
    cx, cy = (L + R) // 2, (T + B) // 2
    half = max(40, int(0.9 * (B - T)))
    ctx = img[max(0, cy - half):min(480, cy + half), max(0, cx - half):min(640, cx + half)]
    wide.append(cv2.resize(ctx, (128, 128), interpolation=cv2.INTER_AREA))
    meta.append(dict(t=round(ep.time_s, 1), true=who, p=info.get("p"), who=info.get("who"), why=info.get("why"), report=bool(info.get("report")),
                     p_same=info.get("p_same"), gather=bool(info.get("gather")), unsure=bool(info.get("unsure")), h=B - T, track=info.get("track")))
agent._zoom_back = zoom_back
track = {}
res = harness.run(agent_path, seed, agent=agent, track=track)
np.savez_compressed(out, crops=np.array(crops, dtype=np.uint8).reshape(-1, 128, 64, 3), wide=np.array(wide, dtype=np.uint8).reshape(-1, 128, 128, 3),
                    meta=json.dumps(dict(seed=seed, night=res["night"], verdicts=[v[3] for v in res["verdicts"]], reads=meta, reports=track.get("reports", [])), default=str))
print(json.dumps(dict(seed=seed, n=len(crops), verdicts=[v[3] for v in res["verdicts"]])))
