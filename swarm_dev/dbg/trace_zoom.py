"""Trace every close-up decision of an agent on one seed, with the truth of who is in the close-up (dev only).
  python dbg/trace_zoom.py AGENT_PY SEED"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import sensor_noise, reports

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab

agent_path, seed = sys.argv[1], int(sys.argv[2])
agent = harness.load_agent(agent_path)
orig_zb = agent._zoom_back
def zoom_back(observation, state):
    wait = agent.zoom_wait
    n0 = len(agent.zoom_log)
    orig_zb(observation, state)
    if len(agent.zoom_log) > n0 and wait is not None:
        env = G["env"]; ep = env._solar
        owners = harness._owners(ep)
        view = sensor_noise.shown_view(ep, "zoom")
        labs = harness._labels(env, ep, view, owners) if view is not None else []
        idx = wait[0]; tr = agent.tracks[idx]
        info = agent.zoom_log[-1]
        # which truth object the agent's person box hits
        dets = agent.zoom_net(observation["zoom"])
        H, W = observation["zoom"].shape[:2]
        near = [d for d in dets if math.hypot((d[2]+d[4])/2-W/2, (d[3]+d[5])/2-H/2) < 0.25*W and d[0]==0]
        person = max(near, key=lambda d: d[1], default=None)
        hit = None
        if person is not None:
            best = 0
            for kind, ident, l, t, r, b, inside in labs:
                iou = harness_iou((person[2],person[3],person[4],person[5]), (l,t,r,b))
                if iou > best: best, hit = iou, (kind, ident, round(iou,2), inside)
        reported = [i for i, o in enumerate(agent.tracks) if o["reported"] and o is not tr]
        print(json.dumps(dict(t=round(ep.time_s,1), n=agent.n, track=idx, hits=tr["hits"], xy=[round(float(v),1) for v in tr["xy"]],
              distinct=[agent.tracks.index(o) for o in agent.tracks if id(o) in tr.get("distinct", set())],
              reported_others=reported, info={k: info[k] for k in info if k not in ("day",)},
              in_zoom=[(k, i, inside) for k, i, l, t, r, b, inside in labs], person_hit=hit)), flush=True)
agent._zoom_back = zoom_back

def harness_iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w*h; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - s
    return s/u if u > 0 else 0.0

track = {}
res = harness.run(agent_path, seed, agent=agent, track=track)
print("RESULT", json.dumps(dict(verdicts=res["verdicts"], reports=track.get("reports"))))
