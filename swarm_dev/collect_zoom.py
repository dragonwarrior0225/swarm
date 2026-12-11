"""Collect labelled zoom frames (development only, uses the simulator's ground truth to pick zoom targets).

Flies agent_v3's patrol with one main feed (colour by day, thermal at night) and, on each new main frame, zooms on one
target: a thief or dog the simulator says is in the frame, else one of the detector's candidates, else now and then a
random point. Day zooms use the 3x lens; night zooms the 7x lens with night vision. harness.run(record=True) keeps every
main and zoom frame with the tight boxes of every thief and decoy in it.

usage: python collect_zoom.py SEED OUT_DIR
"""
import json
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

ZOOM, ZOOM_LENS, ZOOM_BOX, NIGHT_VISION = 8, 9, slice(10, 14), 7


def main(seed, out_dir):
    agent = harness.load_agent("agent_v3.py")
    mod = sys.modules[type(agent).__module__] if type(agent).__module__ in sys.modules else None
    rng = random.Random(seed)
    base_act = agent.act
    st = dict(view=None, labels=[], zoomed={}, n_zoom=0, owners=None)

    def act(obs):
        env = G["env"]
        ep = env._solar
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        state = np.asarray(obs["state"])
        # one feed: colour by day, thermal at night, once the climb has told which
        a = base_act(obs)
        if agent.day is not None:
            a[5] = 0.0 if agent.day else 1.0
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is st["view"]:
            a[ZOOM] = 0.0
            return a
        st["view"] = view
        a[ZOOM] = 0.0
        phase = int(round(state[23]))
        if phase != 2 or agent.day is None or st["n_zoom"] >= 80:
            return a
        want_feed = "colour" if agent.day else "thermal"
        if (view.feed == "thermal") != (want_feed == "thermal"):
            return a
        labels = harness._labels(env, ep, view, st["owners"])
        h, w = view.height, view.width
        targets = []
        for kind, ident, l, t, r, b, inside in labels:
            if kind == "bird" or (r - l) < 3 or (b - t) < 3:
                continue
            key = (kind, ident)
            if st["zoomed"].get(key, 0) >= 8:
                continue
            pri = 0 if kind == "thief" else 1
            targets.append((pri, rng.random(), key, ((l + r) / 2 / w, (t + b) / 2 / h)))
        if not targets:
            img = obs["rgb"] if agent.day else obs["thermal"]
            dets = [d for d in agent.detectors[int(agent.day)](img) if d[1] >= 0.2]
            if dets and rng.random() < 0.5:
                d = dets[0]
                targets.append((2, 0, ("cand", 0), ((d[2] + d[4]) / 2 / w, (d[3] + d[5]) / 2 / h)))
            elif rng.random() < 0.06:
                targets.append((3, 0, ("random", 0), (rng.uniform(0.1, 0.9), rng.uniform(0.3, 0.9))))
        if not targets:
            return a
        targets.sort()
        _p, _r, key, (cx, cy) = targets[0]
        st["zoomed"][key] = st["zoomed"].get(key, 0) + 1
        st["n_zoom"] += 1
        a[ZOOM] = 1.0
        a[ZOOM_LENS] = 1.0
        a[NIGHT_VISION] = 0.0 if agent.day else 1.0
        a[ZOOM_BOX] = (float(np.clip(cx, 0, 1)), float(np.clip(cy, 0, 1)), 0.1, 0.1)
        return a

    agent.act = act
    res = harness.run("agent_v3.py", seed, record=True, out_dir=out_dir, agent=agent)
    res["n_zoom"] = st["n_zoom"]
    res["zoomed"] = {f"{k[0]}:{k[1]}": v for k, v in st["zoomed"].items()}
    res.pop("verdicts", None)
    print(json.dumps(res, default=str), flush=True)




def slim(path):
    """Keep every zoom frame, and only the main frames that show a thief or a dog."""
    import gzip
    import pickle
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    d["frames"] = [f for f in d["frames"] if f["image"] == "zoom"
                   or any(l[0] in ("thief", "dog") for l in f["labels"])]
    with gzip.open(path, "wb", compresslevel=3) as fh:
        pickle.dump(d, fh)


if __name__ == "__main__":
    import os
    main(int(sys.argv[1]), sys.argv[2])
    if os.environ.get("NEG_KEEP") is None:
        slim(os.path.join(sys.argv[2], f"seed_{int(sys.argv[1])}.pkl.gz"))
