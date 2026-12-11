"""Collect labelled zoom frames on the 6.1 simulator (development only: uses the simulator's truth to pick targets).

Flies v12's full patrol (repeated sweeps to the 390 s horizon) with one main feed (colour by day, thermal at night)
and, on each new main frame, zooms 7x (night vision at night) on one target: a thief or a dog the simulator says is
in the frame, else one of the detector's candidates, else now and then a random point. Thief zooms are aimed at the
detector's box when it found him (70 %), as the agent aims, else at his true centre with a little jitter, so the
close-ups show men off-centre and partly cut as they are in a patrol. Labels are body-only boxes (harness._owners
uses theft.person_bodies on 6.1). The agent's own zoom and report presses are suppressed.

usage: SWARM_ROOT=/root/swarm61 python collect61.py SEED OUT_DIR [AGENT]
"""
import json
import os
import random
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

THERMAL, NIGHT_VISION, ZOOM, ZOOM_LENS, ZOOM_BOX, REPORT = 5, 7, 8, 9, slice(10, 14), 14
DETECTOR_AIM = 0.7
MAX_PER_TARGET = {"thief": 12, "dog": 4}
TARGET_GAP_S = 3.0                       # one target's close-ups at least this far apart (not near-copies)
PATROL_S = 360.0                         # non-thief close-ups are paced to last the patrol: ...
OTHER_SHARE = 0.55                       # ... at most this share of the budget used pro rata of time
# at night keep the agent's own feed (thermal and night-mode colour in turn), so the night colour frames, where men
# between the narrow thermal swaths show, are recorded and labelled too; close-ups are still aimed on thermal frames
NIGHT_ALT = os.environ.get("NIGHT_ALT", "1") == "1"


def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def main(seed, out_dir, agent_path):
    agent = harness.load_agent(agent_path)
    rng = random.Random(seed)
    base_act = agent.act
    st = dict(view=None, zoomed={}, last={}, n_zoom=0, owners=None, log=[])

    def act(obs):
        env = G["env"]
        ep = env._solar
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        state = np.asarray(obs["state"])
        a = np.array(base_act(obs), dtype=np.float32)
        a[ZOOM] = 0.0
        a[REPORT] = 0.0
        if agent.day is not None and (agent.day or not NIGHT_ALT):
            a[THERMAL] = 0.0 if agent.day else 1.0
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is st["view"]:
            return a
        st["view"] = view
        phase = int(round(state[23]))
        if phase != 2 or agent.day is None or st["n_zoom"] >= 80:
            return a
        night_colour = NIGHT_ALT and not agent.day and view.feed != "thermal"
        if (view.feed == "thermal") != (not agent.day) and not night_colour:
            return a
        labels = harness._labels(env, ep, view, st["owners"])
        h, w = view.height, view.width
        img = obs["rgb"] if agent.day else obs["thermal"]
        # no detector reads the night colour frame yet: close-ups from it are aimed at the truth, a little off
        dets = [] if night_colour else [d for d in agent.detectors[int(agent.day)](img) if d[0] == 0 and d[1] >= 0.2]
        targets = []
        for kind, ident, l, t, r, b, inside in labels:
            if kind == "bird" or (r - l) < 3 or (b - t) < 3:
                continue
            key = (kind, ident)
            if st["zoomed"].get(key, 0) >= MAX_PER_TARGET.get(kind, 3):
                continue
            if ep.time_s - st["last"].get(key, -99.0) < TARGET_GAP_S:
                continue
            cx, cy = (l + r) / 2 / w, (t + b) / 2 / h
            aim = "truth"
            if kind == "thief":
                over = [d for d in dets if _iou(d[2:], (l, t, r, b)) > 0.1]
                if over and rng.random() < DETECTOR_AIM:
                    d = max(over, key=lambda d: d[1])
                    cx, cy, aim = (d[2] + d[4]) / 2 / w, (d[3] + d[5]) / 2 / h, "det"
                else:
                    jx, jy = max(r - l, 4) / w, max(b - t, 4) / h
                    cx, cy = cx + rng.uniform(-0.5, 0.5) * jx, cy + rng.uniform(-0.5, 0.5) * jy
            pri = 0 if kind == "thief" else 1
            targets.append((pri, rng.random(), key, (cx, cy), aim, b - t))
        # anything but a thief only while under its pro-rata share of the budget
        paced = st["n_zoom"] < 80 * OTHER_SHARE * min(1.0, ep.time_s / PATROL_S) + 4
        if not paced:
            targets = [x for x in targets if x[0] == 0]
        if not targets and paced:
            if dets and rng.random() < 0.25:
                d = dets[0]
                targets.append((2, 0, ("cand", 0), ((d[2] + d[4]) / 2 / w, (d[3] + d[5]) / 2 / h), "cand", d[5] - d[3]))
            elif rng.random() < 0.02:
                targets.append((3, 0, ("random", 0), (rng.uniform(0.1, 0.9), rng.uniform(0.3, 0.9)), "random", 0))
        if not targets:
            return a
        targets.sort(key=lambda x: (x[0], x[1]))
        _p, _r, key, (cx, cy), aim, box_h = targets[0]
        st["zoomed"][key] = st["zoomed"].get(key, 0) + 1
        st["last"][key] = ep.time_s
        st["n_zoom"] += 1
        st["log"].append(dict(t=round(ep.time_s, 1), kind=key[0], id=key[1], aim=aim, feed_h=round(float(box_h), 1)))
        a[ZOOM] = 1.0
        a[ZOOM_LENS] = 1.0
        a[NIGHT_VISION] = 0.0 if agent.day else 1.0
        a[ZOOM_BOX] = (float(np.clip(cx, 0, 1)), float(np.clip(cy, 0, 1)), 0.1, 0.1)
        return a

    agent.act = act
    res = harness.run(agent_path, seed, record=True, out_dir=out_dir, agent=agent)
    res["n_zoom"] = st["n_zoom"]
    res["zoomed"] = {f"{k[0]}:{k[1]}": v for k, v in st["zoomed"].items()}
    res["zoom_targets"] = st["log"]
    res.pop("verdicts", None)
    print(json.dumps(res, default=str), flush=True)


def slim(path, neg_keep):
    """Keep every zoom frame, the main frames that show a thief or a dog, and neg_keep of the others."""
    import gzip
    import pickle
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    rng = random.Random(len(d["frames"]))
    d["frames"] = [f for f in d["frames"] if f["image"] == "zoom"
                   or any(l[0] in ("thief", "dog") for l in f["labels"]) or rng.random() < neg_keep]
    with gzip.open(path, "wb", compresslevel=3) as fh:
        pickle.dump(d, fh)


if __name__ == "__main__":
    seed, out = int(sys.argv[1]), sys.argv[2]
    # harness.run keeps NEG_KEEP (env) of the main frames that show no thief, dog or truck
    main(seed, out, sys.argv[3] if len(sys.argv) > 3 else "v12/drone_agent.py")
