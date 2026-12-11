"""How well the agent places a detected man on the ground (development only: reads the simulator's truth).

Flies the agent unchanged. For every wide detection that lands on a thief (IoU >= 0.3) it places the detection with the
agent's own geometry and terrain twice, through the box centre (as the agent does) and through the box bottom (his
feet), and records both errors against the man's true position at that step, split along and across the drone's line
of sight, with the frame's feed, the man's distance and the detection's height in the frame.

  python placement.py AGENT_PY SEED -> one JSON line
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


class Wrap:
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
    g = type(agent)._act.__globals__            # the agent module's globals (harness does not register it)

    class mod:
        COLOUR_VFOV_DEG = g["COLOUR_VFOV_DEG"]
        THERMAL_VFOV_DEG = g["THERMAL_VFOV_DEG"]
        ground_point = staticmethod(g["ground_point"])
    last = {"dets": None}
    agent.detectors = tuple(Wrap(d, last) for d in agent.detectors)
    st = dict(view=None, owners=None, rows=[])
    base_act = agent.act

    def act(obs):
        env = G["env"]
        ep = env._solar
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        state = np.asarray(obs["state"], dtype=np.float64)
        last["dets"] = None
        a = base_act(obs)
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is st["view"] or agent.day is None or last["dets"] is None:
            return a
        st["view"] = view
        labels = [l for l in harness._labels(env, ep, view, st["owners"]) if l[0] == "thief"]
        if not labels:
            return a
        day = bool(agent.day)
        vfov = mod.COLOUR_VFOV_DEG if day else mod.THERMAL_VFOV_DEG
        height, width = view.height, view.width
        dock = np.asarray(ep.dock_position[:2], dtype=float)
        for d in last["dets"]:
            if d[0] != 0 or d[1] < 0.35:
                continue
            m = max(((_iou(d[2:], l[2:6]), l) for l in labels), default=(0, None), key=lambda z: z[0])
            if m[0] < 0.3:
                continue
            man = ep.theft.men[m[1][1]].actor.at(view.step * SIM_DT)
            true = np.array([man.x, man.y]) - dock
            u = (d[2] + d[4]) / 2.0
            pc = mod.ground_point(state, u, (d[3] + d[5]) / 2.0, width, height, vfov, agent.terrain)
            pb = mod.ground_point(state, u, d[5], width, height, vfov, agent.terrain)
            if pc is None or pb is None:
                continue
            gr = getattr(agent, "ground", None)
            pg = mod.ground_point(state, u, d[5], width, height, vfov, gr) if gr is not None else None
            eye = np.asarray(state[0:2], dtype=float)
            los = true - eye
            rng = float(np.hypot(*los))
            if rng < 1.0:
                continue
            ux, uy = los / rng
            row = dict(day=day, rng=round(rng, 1), v=round(float((d[3] + d[5]) / 2.0 / height), 3), score=round(float(d[1]), 2),
                       boxh=round(float(d[5] - d[3]), 1), inside=bool(m[1][6]))
            for tag, p in (("c", pc), ("b", pb), ("g", pg)):
                if p is None:
                    continue
                e = np.asarray(p) - true
                row[tag + "_along"] = round(float(e[0] * ux + e[1] * uy), 2)
                row[tag + "_across"] = round(float(-e[0] * uy + e[1] * ux), 2)
            st["rows"].append(row)
        return a

    agent.act = act
    harness.run(agent_path, seed, agent=agent)
    print(json.dumps(dict(seed=int(seed), rows=st["rows"])), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
