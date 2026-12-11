"""Log an agent's patrol: its close-up decisions (as collect63.py) and, for every main-camera frame it detected on,
its person detections with their placed positions and which thief each is on (development only; no images kept).

  python frames63.py AGENT_PY SEED OUT_JSON
"""
import json
import math
import sys

import numpy as np

import harness
import collect63
from swarm.challenge_families.solar_patrol import sensor_noise

G = collect63.G


class Wrap:
    def __init__(self, d, last):
        self.d, self.last = d, last

    def __call__(self, img):
        out = self.d(img)
        self.last["dets"] = out
        return out

    def __getattr__(self, k):
        return getattr(self.d, k)


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    g = type(agent)._act.__globals__
    last = {"dets": None}
    agent.detectors = tuple(Wrap(d, last) for d in agent.detectors)
    if getattr(agent, "night_colour", None) is not None:
        agent.night_colour = Wrap(agent.night_colour, last)
    frames = []
    st = dict(view=None, owners=None)
    base_act = agent.act

    def act(obs):
        env = G.get("env")
        last["dets"] = None
        a = base_act(obs)
        if env is None or last["dets"] is None or agent.day is None:
            return a
        ep = env._solar
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is st["view"]:
            return a
        st["view"] = view
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        state = np.asarray(obs["state"], dtype=np.float64)
        labels = [l for l in harness._labels(env, ep, view, st["owners"]) if l[0] in ("thief", "dog")]
        day = bool(agent.day)
        vfov = g["COLOUR_VFOV_DEG"] if view.feed == "colour" else g["THERMAL_VFOV_DEG"]
        ground = getattr(agent, "ground", None) or agent.terrain
        feet = g.get("PLACE_FEET", False)
        dets = []
        for d in last["dets"]:
            if d[0] != 0 or d[1] < 0.3:
                continue
            if (day or view.feed == "colour") and (d[3] + d[5]) / 2.0 < g["DAY_MIN_V"] * view.height:
                continue
            v = d[5] if feet else (d[3] + d[5]) / 2.0
            xy = g["ground_point"](state, (d[2] + d[4]) / 2.0, v, view.width, view.height, vfov, ground)
            if xy is None:
                continue
            m = max(((collect63._iou(d[2:], l[2:6]), l) for l in labels), default=(0.0, None), key=lambda z: z[0])
            who = None
            if m[1] is not None and m[0] >= 0.3:
                who = int(m[1][1]) if m[1][0] == "thief" else "dog"
            dets.append([round(float(d[1]), 3), round(float(xy[0]), 2), round(float(xy[1]), 2),
                         [round(float(x), 1) for x in d[2:]], who])
        frames.append(dict(n=int(agent.n), t=round(float(ep.time_s), 1), feed=view.feed, dets=dets,
                           drone=[round(float(x), 2) for x in state[0:2]]))
        return a

    agent.act = act
    # the close-up decisions as collect63 logs them, written beside the frames
    tmp = out_path + ".reads"
    harness_run = harness.run

    def run_and_keep(*args, **kwargs):
        return harness_run(*args, **kwargs)

    collect63.harness.run = run_and_keep
    collect63_main_agent = agent

    def load_same(_path):
        return collect63_main_agent

    collect63.harness.load_agent = load_same
    collect63.main(agent_path, seed, tmp)
    out = json.load(open(tmp))
    out["frames"] = frames
    with open(out_path, "w") as fh:
        json.dump(out, fh)
    import os
    os.remove(tmp)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
