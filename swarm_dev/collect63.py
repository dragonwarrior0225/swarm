"""Log an agent's own close-up decisions in a real patrol, with the truth (development only; no frames are kept).

Flies the agent unchanged. For every close-up it reads: the decision number and time, its track and the track's
placed position, the person box and score its zoom network gave, the look vector it computed, the reported men at
that moment (live position, last seen, position and time of the report, look vectors), whether it reported, held
(same man) or deferred (fence), which thief the box is on (IoU >= 0.5) and whether he stood inside the fence, and the
true position of that thief. Also each report's verdict.

  python collect63.py AGENT_PY SEED OUT_JSON
"""
import json
import math
import sys

import numpy as np

import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs


def grab(task):
    env, obs = _orig(task)
    G["env"] = env
    return env, obs


harness.make_env_with_initial_obs = grab


def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def r3(v):
    return [round(float(x), 3) for x in v]


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    g = type(agent)._act.__globals__
    centre = float(g.get("CENTRE_SHARE", 0.25))
    st = dict(owners=None, reads=[])
    base_zoom_back = agent._zoom_back

    def zoom_back(observation, state):
        k, wait = len(agent.zoom_log), agent.zoom_wait
        base_zoom_back(observation, state)
        if len(agent.zoom_log) <= k or wait is None:
            return
        env = G["env"]
        ep = env._solar
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        view = sensor_noise.shown_view(ep, "zoom")
        idx = wait[0]
        tr = agent.tracks[idx]
        info = agent.zoom_log[-1]
        image = observation["zoom"]
        H, W = image.shape[:2]
        dets = agent.zoom_net(image)
        near = [d for d in dets if math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < centre * W]
        best = max(near, key=lambda d: d[1]) if near else None
        person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
        who, inside, true_xy = None, False, None
        labels = harness._labels(env, ep, view, st["owners"]) if view is not None else []
        if person is not None:
            m = max(((_iou(person[2:], l[2:6]), l) for l in labels if l[0] in ("thief", "dog", "truck")),
                    default=(0.0, None), key=lambda z: z[0])
            if m[1] is not None and m[0] >= 0.5:
                if m[1][0] == "thief":
                    who, inside = int(m[1][1]), bool(m[1][6])
                    man = ep.theft.men[who].actor.at(view.step * SIM_DT)
                    true_xy = r3(np.array([man.x, man.y]) - np.asarray(ep.dock_position[:2], dtype=float))
                else:
                    who = m[1][0]
            elif m[0] > 0.1:
                who = "badbox"
            else:
                who = "none"
        emb = None
        if tr.get("emb") and "reid" in info:
            emb = r3(tr["emb"][-1])
        fence_m = None
        if agent.fence is not None:
            xy = np.asarray(tr["xy"], dtype=float)
            ins = bool(g["_inside"](agent.fence, xy[None])[0])
            dist = float(g["_edge_distance"](agent.fence, xy[None])[0])
            fence_m = round(dist if ins else -dist, 2)
        reported = []
        for j, o in enumerate(agent.tracks):
            if j == idx or not o["reported"]:
                continue
            reported.append(dict(track=j, xy=r3(o["xy"]), last_n=int(o.get("last_n", -1)),
                                 rep_xy=r3(o["rep_xy"]) if "rep_xy" in o else None, rep_n=int(o.get("rep_n", -1)),
                                 embs=[r3(e) for e in o.get("emb", [])][-4:], who=o.get("_who")))
        rec = dict(n=int(agent.n), t=round(float(ep.time_s), 1), track=idx, xy=r3(tr["xy"]), hits=int(tr["hits"]),
                   p=round(float(person[1]), 4) if person else 0.0, best_is_person=bool(best is not None and best[0] == 0),
                   dog=round(float(max((d[1] for d in near if d[0] == 1), default=0.0)), 4),
                   box=r3(person[2:]) if person else None, emb=emb, report=bool(info.get("report")),
                   deferred=bool(info.get("deferred")), held=bool(info.get("reid") and info["reid"][0] is not None),
                   who=who, inside=inside, true_xy=true_xy, fence_m=fence_m, reported=reported,
                   drone=r3(np.asarray(state[0:2], dtype=float)))
        if info.get("report"):
            tr["_who"] = who
        st["reads"].append(rec)

    agent._zoom_back = zoom_back
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    out = dict(seed=int(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               found=[r["who"]["thief"] for r in track.get("reports", []) if r["verdict"] == "valid" and r.get("who")],
               reads=st["reads"])
    with open(out_path, "w") as fh:
        json.dump(out, fh)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
