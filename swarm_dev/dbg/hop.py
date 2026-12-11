"""How often the agent's wide-frame tracks hop from one thief to another (development only).

Per main frame, each thief in view is matched (by box overlap) to the agent's track on him, if any; a track already
put down as a reported man ("man k") is checked against who man k really is (the thief in the close-up he was reported
on). Per thief: frames on no track, on an unlabelled track, on his own man's track, on ANOTHER man's track (a hop), and
whether he was ever reported validly.

  python dbg/hop.py AGENT_PY SEED OUT_JSON
"""
import json, math, sys
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


agent_path, seed, out_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
agent = harness.load_agent(agent_path)
truth_of_man = {}            # ledger index -> thief id (or a string for a bad report)
per = {}                     # thief -> counters
events = []

base_zoom = agent._zoom_back
def zoom_back(observation, state):
    n_men = len(agent.men)
    base_zoom(observation, state)
    if len(agent.men) > n_men:
        env = G["env"]; ep = env._solar
        view = sensor_noise.shown_view(ep, "zoom")
        info = agent.zoom_log[-1]
        who = "?"
        if view is not None and info.get("box"):
            labs = harness._labels(env, ep, view, harness._owners(ep))
            m = max(((iou(info["box"], l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
            if m[1] is not None and m[0] >= 0.5:
                who = int(m[1][1]) if m[1][0] == "thief" else m[1][0]
            else:
                who = "badbox"
        truth_of_man[len(agent.men) - 1] = who
agent._zoom_back = zoom_back

base_look = agent._look
last = {"v": None}
def look(observation, state, phase):
    k = agent.frame_id
    base_look(observation, state, phase)
    env = G["env"]; ep = env._solar
    if agent.frame_id == k or ep.theft is None:
        return
    view = sensor_noise.shown_view(ep, "feed")
    if view is None or view is last["v"]:
        return
    last["v"] = view
    for kind, ident, l, t, r, b, inside in harness._labels(env, ep, view, harness._owners(ep)):
        if kind != "thief" or not inside or b - t < 8:
            continue
        c = per.setdefault(int(ident), dict(seen=0, none=0, free=0, own=0, other=0, hop_to=[]))
        c["seen"] += 1
        best = None
        for i, tr in enumerate(agent.tracks):
            f = tr.get("frame")
            if tr["last_frame"] == agent.frame_id and f is not None:
                v = iou(f["box"], (l, t, r, b))
                if v > 0.3 and (best is None or v > best[0]):
                    best = (v, i, tr)
        if best is None:
            c["none"] += 1
        elif best[2].get("man") is None:
            c["free"] += 1
        elif truth_of_man.get(best[2]["man"]) == int(ident):
            c["own"] += 1
        else:
            c["other"] += 1
            c["hop_to"].append((round(ep.time_s, 1), best[2]["man"], truth_of_man.get(best[2]["man"]), best[1]))
agent._look = look

track = {}
res = harness.run(agent_path, seed, agent=agent, track=track)
got = {q["who"]["thief"] for q in track.get("reports", []) if q["verdict"] == "valid" and q["who"]}
out = dict(seed=seed, night=res["night"], threats=res["threats"], missed=res["missed"], fa=res["false_alarms"],
           verdicts=[v[3] for v in res["verdicts"]], truth_of_man={str(k): v for k, v in truth_of_man.items()},
           thieves={str(k): dict(v, reported=k in got, hop_to=v["hop_to"][:20]) for k, v in per.items()})
json.dump(out, open(out_path, "w"), default=str)
