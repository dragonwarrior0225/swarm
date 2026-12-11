"""Per wide frame showing a given thief inside: the agent's detections on him and why no zoom (dev only).
  python dbg/trace_frames.py AGENT_PY SEED THIEF"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import sensor_noise, theft as theft_mod
from swarm.constants import SIM_DT

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab
agent_path, seed, who = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
agent = harness.load_agent(agent_path)

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w*h; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - s
    return s/u if u > 0 else 0.0

dets_seen = {}
for k, det in enumerate(agent.detectors):
    def wrap(img, det=det):
        out = det(img); dets_seen["last"] = out; return out
    agent.detectors = tuple(agent.detectors)
wrapped = []
for det in agent.detectors:
    class W:
        def __init__(s, d): s.d = d
        def __call__(s, img):
            out = s.d(img); dets_seen["last"] = out; return out
        def __getattr__(s, k): return getattr(s.d, k)
    wrapped.append(W(det))
agent.detectors = tuple(wrapped)
if getattr(agent, "night_colour", None) is not None:
    agent.night_colour = W(agent.night_colour)

orig_look = agent._look
last_view = {"v": None}
def look(observation, state, phase):
    dets_seen["last"] = None
    ntr = len(agent.tracks)
    orig_look(observation, state, phase)
    env = G["env"]; ep = env._solar
    view = sensor_noise.shown_view(ep, "feed")
    if view is None or view is last_view["v"] or dets_seen["last"] is None:
        return
    last_view["v"] = view
    labs = harness._labels(env, ep, view, harness._owners(ep))
    mine = [l for l in labs if l[0] == "thief" and l[1] == who]
    man = ep.theft.men[who]
    fr = man.actor.at(ep.step * SIM_DT)
    if not mine:
        return
    k, i, l, t, r, b, inside = mine[0]
    best = max(((iou(d[2:], (l, t, r, b)), d) for d in dets_seen["last"]), default=(0, None), key=lambda x: x[0])
    pos = np.asarray(env.pos[0][:2]) - ep.dock_position[:2]
    truth_xy = (fr.x - ep.dock_position[0], fr.y - ep.dock_position[1])
    hag = float(state[7]) - agent.terrain.at(np.asarray(state[0:2], dtype=float), update=False)
    zr = agent.zoom_req
    print(json.dumps(dict(t=round(ep.time_s, 1), feed=view.feed, inside=inside, stage=str(fr.stage), box=[round(l), round(t), round(r), round(b)],
        truth=[round(float(v), 1) for v in truth_xy], drone=[round(float(v), 1) for v in pos], hag=round(hag, 1),
        det=None if best[1] is None else dict(iou=round(best[0], 2), cls=best[1][0], s=round(best[1][1], 2)),
        zoom_req=None if zr is None else zr[0], zoom_wait=agent.zoom_wait is not None, report_req=agent.report_req is not None,
        ntracks=len(agent.tracks), new=len(agent.tracks) - ntr)), flush=True)
agent._look = look
track = {}
res = harness.run(agent_path, seed, agent=agent, track=track)
print("RESULT", json.dumps(dict(verdicts=res["verdicts"], reports=track.get("reports"))))
