"""Where each thief is lost in a real patrol of an agent (development only: reads the simulator's truth).

Flies the agent unchanged and, per thief, counts: main-camera frames that show him inside the fence in the feed the
agent detects on and in the other feed, frames where the agent's wide detector found him (IoU >= 0.3, any score and
at the zoom-request score), the agent's zoom requests aimed at him (the request's pixel inside his box in the frame it
was asked on), its close-ups whose person box is his (IoU >= 0.5) and their best score, and its reports on him with
their verdicts. Also, for each zoom request, which kind of object it was aimed at.

  python funnel.py AGENT_PY SEED  -> one JSON line
"""
import json
import math
import sys

import numpy as np

import harness
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs


def grab(task):
    env, obs = _orig(task)
    G["env"] = env
    return env, obs


harness.make_env_with_initial_obs = grab
ZOOM, ZOOM_BOX = 8, slice(10, 14)


def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def man():
    return dict(feed=0, other=0, det=0, det_cand=0, req=0, zoomed=0, best_p=0.0, held=0, deferred=0, reported=[], hmax=0)


class Wrap:
    """A wide detector that keeps its last output."""

    def __init__(self, d, last):
        self.d, self.last = d, last

    def __call__(self, img):
        out = self.d(img)
        self.last["dets"] = out
        return out

    def __getattr__(self, k):
        return getattr(self.d, k)


def main(agent_path, seed):
    agent = harness.load_agent(agent_path)
    mod = sys.modules.get(type(agent).__module__)
    cand = float(getattr(mod, "CAND_SCORE", 0.35))
    centre = float(getattr(mod, "CENTRE_SHARE", 0.25))
    st = dict(view=None, owners=None, men={}, req=[])
    last = {"dets": None}
    agent.detectors = tuple(Wrap(d, last) for d in agent.detectors)
    if getattr(agent, "night_colour", None) is not None:
        agent.night_colour = Wrap(agent.night_colour, last)      # its night colour frames are a detection feed too
    base_zoom_back = agent._zoom_back

    def zoom_back(observation, state):
        k, wait = len(agent.zoom_log), agent.zoom_wait
        base_zoom_back(observation, state)
        if len(agent.zoom_log) > k and wait is not None:
            env = G["env"]
            ep = env._solar
            view = sensor_noise.shown_view(ep, "zoom")
            if view is None:
                return
            labels = harness._labels(env, ep, view, st["owners"])
            info = agent.zoom_log[-1]
            image = observation["zoom"]
            H, W = image.shape[:2]
            dets = agent.zoom_net(image)
            near = [d for d in dets if math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < centre * W]
            person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
            if person is None:
                return
            m = max(((_iou(person[2:], l[2:6]), l) for l in labels if l[0] == "thief"), default=(0.0, None), key=lambda z: z[0])
            if m[0] >= 0.5:
                who, inside = int(m[1][1]), bool(m[1][6])
                x = st["men"].setdefault(who, man())
                x["zoomed"] += 1
                if inside:
                    x["best_p"] = max(x["best_p"], float(person[1]))
                x["held"] += int(bool(info.get("reid") and info["reid"][0] is not None and not info.get("report")))
                x["deferred"] += int(bool(info.get("deferred")))

    agent._zoom_back = zoom_back
    base_act = agent.act

    def act(obs):
        env = G["env"]
        ep = env._solar
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        last["dets"] = None
        a = base_act(obs)
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is st["view"] or agent.day is None:
            return a
        st["view"] = view
        labels = harness._labels(env, ep, view, st["owners"])
        det_feed = "colour" if agent.day else "thermal"
        ncol = (not agent.day and view.feed == "colour" and getattr(agent, "night_colour", None) is not None
                and getattr(agent.night_colour, "session", None) is not None)
        dets = last["dets"] if (view.feed == det_feed or ncol) else None
        for kind, ident, l, t, r, b, inside in labels:
            if kind != "thief" or not inside or (b - t) < 4:
                continue
            x = st["men"].setdefault(int(ident), man())
            if view.feed != det_feed and not ncol:
                x["other"] += 1
                continue
            x["feed"] += 1
            x["hmax"] = max(x["hmax"], int(b - t))
            if dets:
                ov = [d for d in dets if d[0] == 0 and _iou(d[2:], (l, t, r, b)) >= 0.3]
                if ov:
                    x["det"] += 1
                    if max(d[1] for d in ov) >= cand:
                        x["det_cand"] += 1
        if a[ZOOM] > 0.5:
            cx, cy = float(a[ZOOM_BOX][0]) * view.width, float(a[ZOOM_BOX][1]) * view.height
            hit = None
            for kind, ident, l, t, r, b, inside in labels:
                if l - 4 <= cx <= r + 4 and t - 4 <= cy <= b + 4:
                    hit = (kind, int(ident), bool(inside))
            st["req"].append(hit[0] if hit else "none")
            if hit and hit[0] == "thief":
                st["men"].setdefault(hit[1], man())["req"] += 1
        return a

    agent.act = act
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    for rep in track.get("reports", []):
        if rep.get("who"):
            st["men"].setdefault(int(rep["who"]["thief"]), man())["reported"].append(rep["verdict"])
    out = dict(seed=int(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               men={str(k): v for k, v in st["men"].items()},
               req=dict(thief=st["req"].count("thief"), dog=st["req"].count("dog"), none=st["req"].count("none"),
                        other=len(st["req"]) - st["req"].count("thief") - st["req"].count("dog") - st["req"].count("none")))
    print(json.dumps(out, default=str), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
