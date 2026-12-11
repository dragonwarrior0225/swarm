"""Collect labelled frames on the 6.1 simulator as the agent itself flies (development only: reads the truth).

Differs from collect61.py in whose close-ups are recorded. The agent's own zoom requests go through untouched, so the
close-ups the zoom network is trained on include exactly the ones the agent asks for in a patrol, the false
candidates (panels, dogs, shadows, a man half out of frame) that end as false alarms among them. Between them the
collector adds its own close-ups of the thieves and dogs the simulator says are in the frame (aimed at the agent's
wide box when it found the man, else at his true centre with a little jitter), and now and then of a random point.
The two never overlap: the collector waits while the agent's close-up is out, and holds the agent back while its
own is. The agent's report presses are suppressed, but its state runs as if each report was made, so its later
zooms are the ones it would ask for. Labels are body-only boxes (theft.person_bodies), as the reports are judged.

usage: python collect62.py SEED OUT_DIR [AGENT]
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

NIGHT_VISION, ZOOM, ZOOM_LENS, ZOOM_BOX, REPORT = 7, 8, 9, slice(10, 14), 14
THERMAL = 5
ZOOM_AGE, ZOOMS_LEFT = 29, 30
DETECTOR_AIM = 0.7
MAX_PER_TARGET = {"thief": 10, "dog": 3}
TARGET_GAP_S = 3.0                 # one target's close-ups at least this far apart (not near-copies)
OWN_BUDGET = 46                    # the collector's own close-ups; the rest of the 80 stay the agent's
AGENT_RESERVE = 30                 # never leave the agent fewer than this
HOLD_DECISIONS = 10                # a close-up is back within this many decisions
NIGHT_ALT = os.environ.get("NIGHT_ALT", "1") == "1"


def _iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def main(seed, out_dir, agent_path):
    agent = harness.load_agent(agent_path)
    rng = random.Random(seed % (2 ** 63))
    base_act = agent.act
    st = dict(view=None, zoomed={}, last={}, own=0, agent=0, owners=None, log=[], hold_until=-1, n=0)

    # hold the agent back while the collector's own close-up is out, so it never reads that one as its own
    base_zoomable = agent._zoomable

    def zoomable(tr, xy):
        if st["n"] < st["hold_until"]:
            return False
        return base_zoomable(tr, xy)

    agent._zoomable = zoomable

    # what the agent read in each of its own close-ups, with the decision it was read on (harness frame "decision"
    # is this minus one), its track's place and the look (re-id vector) it kept, for fitting the same-man decision
    base_zoom_back = agent._zoom_back
    st["agent_reads"] = []

    def zoom_back(observation, state):
        k, wait = len(agent.zoom_log), agent.zoom_wait
        base_zoom_back(observation, state)
        if len(agent.zoom_log) > k and wait is not None:
            idx = wait[0]
            tr = agent.tracks[idx]
            info = dict(agent.zoom_log[-1])
            emb = tr.get("emb") or []
            info.update(n=st["n"], track=idx, t=round(float(G["env"]._solar.time_s), 1),
                        reported_tracks=[[i, round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1), int(o.get("last_n", -1)),
                                          int(bool(o.get("runner")))] for i, o in enumerate(agent.tracks)
                                         if o["reported"] and i != idx],
                        agent_n=int(agent.n), hits=int(tr["hits"]), zoom_hist=[[int(a), round(float(b), 3), round(float(c), 3)]
                                                                               for a, b, c in tr.get("zoom_hist", [])],
                        emb=[round(float(v), 4) for v in emb[-1]] if emb else None)
            st["agent_reads"].append(info)

    agent._zoom_back = zoom_back

    def act(obs):
        env = G["env"]
        ep = env._solar
        st["n"] += 1
        if st["owners"] is None:
            st["owners"] = harness._owners(ep)
        state = np.asarray(obs["state"])
        a = np.array(base_act(obs), dtype=np.float32)
        a[REPORT] = 0.0
        if agent.day is not None and (agent.day or not NIGHT_ALT):
            a[THERMAL] = 0.0 if agent.day else 1.0
        zooms_left = int(round(float(state[ZOOMS_LEFT])))
        if a[ZOOM] > 0.5:
            # the agent's own close-up: let it through and log it
            st["agent"] += 1
            st["log"].append(dict(t=round(ep.time_s, 1), kind="agent", id=-1, aim="agent", feed_h=0.0))
            return a
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is st["view"]:
            return a
        st["view"] = view
        phase = int(round(state[23]))
        if phase != 2 or agent.day is None or st["own"] >= OWN_BUDGET or zooms_left <= AGENT_RESERVE:
            return a
        if agent.zoom_wait is not None or agent.report_req is not None or agent.zoom_req is not None:
            return a
        night_colour = NIGHT_ALT and not agent.day and view.feed != "thermal"
        if (view.feed == "thermal") != (not agent.day) and not night_colour:
            return a
        labels = harness._labels(env, ep, view, st["owners"])
        h, w = view.height, view.width
        img = obs["rgb"] if agent.day else obs["thermal"]
        dets = [] if night_colour else [d for d in agent.detectors[int(agent.day)](img) if d[0] == 0 and d[1] >= 0.2]
        targets = []
        for kind, ident, l, t, r, b, inside in labels:
            if kind not in ("thief", "dog") or (r - l) < 3 or (b - t) < 3:
                continue
            key = (kind, ident)
            if st["zoomed"].get(key, 0) >= MAX_PER_TARGET[kind]:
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
        # dogs only while under their pro-rata share of the collector's budget
        paced = st["own"] < OWN_BUDGET * 0.4 * min(1.0, ep.time_s / 360.0) + 3
        if not paced:
            targets = [x for x in targets if x[0] == 0]
        if not targets and paced and rng.random() < 0.02:
            targets.append((3, 0, ("random", 0), (rng.uniform(0.1, 0.9), rng.uniform(0.3, 0.9)), "random", 0))
        if not targets:
            return a
        targets.sort(key=lambda x: (x[0], x[1]))
        _p, _r, key, (cx, cy), aim, box_h = targets[0]
        st["zoomed"][key] = st["zoomed"].get(key, 0) + 1
        st["last"][key] = ep.time_s
        st["own"] += 1
        st["hold_until"] = st["n"] + HOLD_DECISIONS
        st["log"].append(dict(t=round(ep.time_s, 1), kind=key[0], id=key[1], aim=aim, feed_h=round(float(box_h), 1)))
        a[ZOOM] = 1.0
        a[ZOOM_LENS] = 1.0
        a[NIGHT_VISION] = 0.0 if agent.day else 1.0
        a[ZOOM_BOX] = (float(np.clip(cx, 0, 1)), float(np.clip(cy, 0, 1)), 0.1, 0.1)
        return a

    agent.act = act
    res = harness.run(agent_path, seed, record=True, out_dir=out_dir, agent=agent)
    slim(os.path.join(out_dir, f"seed_{seed}.pkl.gz"), seed)
    res["n_zoom_own"] = st["own"]
    res["n_zoom_agent"] = st["agent"]
    res["zoomed"] = {f"{k[0]}:{k[1]}": v for k, v in st["zoomed"].items()}
    res["zoom_targets"] = st["log"]
    res["agent_reads"] = st["agent_reads"]
    res["track_xy"] = [[round(float(v), 1) for v in tr["xy"]] + [int(tr["reported"])] for tr in agent.tracks]
    res.pop("verdicts", None)
    print(json.dumps(res, default=str), flush=True)


DECOY_KEEP = 0.5       # main frames showing a dog or the truck but no thief
EMPTY_KEEP = 0.5       # of the empty main frames harness.run kept (NEG_KEEP), so 5 % of them in all


def slim(path, seed):
    """Keep every close-up and every main frame that shows a thief; DECOY_KEEP of those with only a dog or the truck,
    EMPTY_KEEP of the empty ones. The disk holds ~60 MB a seed this way instead of ~100."""
    import gzip
    import pickle
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    rng = random.Random(seed % (2 ** 63) + 7)
    kept = []
    for f in d["frames"]:
        kinds = {l[0] for l in f["labels"]}
        if f["image"] == "zoom" or "thief" in kinds:
            kept.append(f)
        elif kinds & {"dog", "truck"}:
            if rng.random() < DECOY_KEEP:
                kept.append(f)
        elif rng.random() < EMPTY_KEEP:
            kept.append(f)
    d["frames"] = kept
    tmp = path + ".tmp"
    with gzip.open(tmp, "wb", compresslevel=3) as fh:
        pickle.dump(d, fh)
    os.replace(tmp, path)


if __name__ == "__main__":
    seed, out = int(sys.argv[1]), sys.argv[2]
    # harness.run keeps NEG_KEEP (env) of the main frames that show no thief, dog or truck
    main(seed, out, sys.argv[3] if len(sys.argv) > 3 else "v19/drone_agent.py")
