"""Replay an agent on a seed and save every reported close-up with the agent's box (red) and the true boxes (green
thief, blue other), plus the verdict (development only).  python dbg/dump_reports.py AGENT_PY SEED OUT_DIR"""
import json, math, os, sys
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
os.makedirs(out, exist_ok=True)
agent = harness.load_agent(agent_path)
saved = []
base = agent._zoom_back
def zoom_back(observation, state):
    n0 = len(agent.zoom_log)
    base(observation, state)
    if len(agent.zoom_log) > n0 and (agent.zoom_log[-1].get("report") or os.environ.get("DUMP_ALL")):
        env = G["env"]; ep = env._solar
        view = sensor_noise.shown_view(ep, "zoom")
        img = (np.asarray(observation["zoom"]) * 255).round().clip(0, 255).astype(np.uint8)[:, :, ::-1].copy()
        labs = harness._labels(env, ep, view, harness._owners(ep)) if view is not None else []
        for kind, ident, l, t, r, b, inside in labs:
            col = (0, 200, 0) if kind == "thief" else (255, 120, 0)
            cv2.rectangle(img, (int(l), int(t)), (int(r), int(b)), col, 1)
            cv2.putText(img, f"{kind}{ident}{'in' if inside else 'out'}", (int(l), max(10, int(t) - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, col, 1)
        info = agent.zoom_log[-1]
        bx = info.get("box")
        if bx:
            cv2.rectangle(img, (int(bx[0]), int(bx[1])), (int(bx[2]), int(bx[3])), (0, 0, 255), 1)
        name = f"{out}/r{len(saved):02d}_t{ep.time_s:.1f}.png"
        cv2.imwrite(name, img)
        saved.append(dict(t=round(ep.time_s, 1), file=name, p=info.get("p"), box=bx, labels=[l[:2] + tuple(round(float(v)) for v in l[2:6]) + (l[6],) for l in labs]))
agent._zoom_back = zoom_back
track = {}
res = harness.run(agent_path, seed, agent=agent, track=track)
for s_, rep in zip(saved, track.get("reports", [])):
    s_["verdict"] = rep["verdict"]
print(json.dumps(dict(seed=seed, verdicts=[v[3] for v in res["verdicts"]], saved=saved), default=str))
