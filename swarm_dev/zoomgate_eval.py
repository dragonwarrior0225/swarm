"""The agent's close-up decision replayed offline on recorded close-ups (development only).

For each zoom model and rule, over every close-up of the given seeds: the agent takes the strongest detection near the
centre and reports a person when that one is a person at or above its threshold. The report is valid when its box
overlaps a thief's body box by IoU >= 0.5; anything else would be a false alarm (on a dog, a half body, nothing).
The agent's own close-ups (collect62 logs them) are counted apart: they are the ones a patrol really reports from.

  python zoomgate_eval.py "data/c62_val/*.pkl.gz" v19/model_zoom.onnx models/zoom_g0/model.onnx ...

Box rules: top = the strongest person box (the agent today); grow = the strongest box widened to the union of the
person boxes that mostly lie on it (a man cut in two by a panel or bushes gives two boxes).
"""
import glob
import gzip
import json
import math
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from det import decode, iou  # noqa: E402

CENTRE_SHARE = 0.25
LOG = {"c62_val": "logs/collect_c62_val.jsonl", "c62": "logs/collect_c62.jsonl"}


def agent_decisions(path):
    """The decision numbers of the agent's own close-up reads in this seed's collection log, if logged."""
    seed = int(os.path.basename(path)[5:-7])
    ds = os.path.basename(os.path.dirname(path))
    log = LOG.get(ds)
    if not log or not os.path.exists(log):
        return set()
    for line in open(log):
        if f'"seed": {seed},' in line:
            r = json.loads(line)
            return {a["n"] - 1 for a in r.get("agent_reads", [])}
    return set()


def frames_of(path):
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    mine = agent_decisions(path)
    out = []
    for f in d["frames"]:
        if f["image"] != "zoom":
            continue
        out.append(dict(img=f["img"], labels=f["labels"], night=bool(f["night"]), agent=f["decision"] in mine,
                        seed=d["result"]["seed"]))
    return out


def run_model(args):
    model, frames = args
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    s = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
    res = []
    for f in frames:
        x = np.ascontiguousarray(f["img"].astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
        res.append(decode(s.run(None, {"x": x})[0][0], thresh=0.1))
    return res


def grow(person, near):
    """The person box widened to every other person box that lies mostly on it (>= 60 % of the smaller's area)."""
    l, t, r, b = person[2:]
    for d in near:
        if d is person or d[0] != 0 or d[1] < 0.25:
            continue
        L, T, R, B = d[2:]
        w = max(0.0, min(r, R) - max(l, L))
        h = max(0.0, min(b, B) - max(t, T))
        small = min((r - l) * (b - t), (R - L) * (B - T))
        if small > 0 and w * h >= 0.6 * small:
            l, t, r, b = min(l, L), min(t, T), max(r, R), max(b, B)
    return (person[0], person[1], l, t, r, b)


def decide(f, dets, thr, rule):
    H, W = f["img"].shape[:2]
    near = [d for d in dets if math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < CENTRE_SHARE * W]
    best = max(near, key=lambda d: d[1]) if near else None
    person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
    if person is None or best is None or best[0] != 0 or person[1] < thr:
        return None
    return grow(person, near) if rule == "grow" else person


def score(frames, dets, thr_day, thr_night, rule, only_agent=None):
    s = dict(n=0, centred=0, hit=0, fa=0, fa_dog=0, fa_box=0, fa_none=0, miss=0)
    for f, ds in zip(frames, dets):
        if only_agent is not None and f["agent"] != only_agent:
            continue
        s["n"] += 1
        H, W = f["img"].shape[:2]
        rep = decide(f, ds, thr_night if f["night"] else thr_day, rule)
        tb = [l[2:6] for l in f["labels"] if l[0] == "thief"]
        centred = any(math.hypot((l + r) / 2 - W / 2, (t + b) / 2 - H / 2) < CENTRE_SHARE * W and (b - t) >= 12
                      for (l, t, r, b) in tb)
        s["centred"] += int(centred)
        if rep is None:
            s["miss"] += int(centred)
            continue
        if any(iou(rep[2:], g) >= 0.5 for g in tb):
            s["hit"] += 1
            continue
        s["fa"] += 1
        if any(iou(rep[2:], g) > 0.1 for g in tb):
            s["fa_box"] += 1
        elif any(l[0] == "dog" and iou(rep[2:], l[2:6]) > 0.1 for l in f["labels"]):
            s["fa_dog"] += 1
        else:
            s["fa_none"] += 1
    return s


def main():
    files = sorted({x for p in sys.argv[1].split(",") for x in glob.glob(p)})
    models = sys.argv[2:]
    with Pool(min(16, len(files))) as pool:
        frames = [f for part in pool.map(frames_of, files) for f in part]
    n_agent = sum(f["agent"] for f in frames)
    print(f"{len(frames)} close-ups from {len(files)} seeds ({n_agent} the agent's own), "
          f"{sum(f['night'] for f in frames)} at night")
    chunks = [frames[i::16] for i in range(16)]
    for model in models:
        with Pool(16) as pool:
            parts = pool.map(run_model, [(model, c) for c in chunks])
        dets = [None] * len(frames)
        for k, part in enumerate(parts):
            for j, d in enumerate(part):
                dets[k + 16 * j] = d
        print(f"\n== {model}")
        for rule in ("top", "grow"):
            for td, tn in ((0.5, 0.6), (0.55, 0.65), (0.6, 0.7), (0.65, 0.75), (0.7, 0.8), (0.75, 0.85)):
                line = f"  {rule:4} thr {td:.2f}/{tn:.2f}:"
                for label, only in (("all", None), ("agent's", True)):
                    for night in (False, True):
                        sub = [(f, d) for f, d in zip(frames, dets) if f["night"] == night]
                        s = score([x[0] for x in sub], [x[1] for x in sub], td, tn, rule, only)
                        line += (f"  {label} {'night' if night else 'day'} hit {s['hit']}/{s['centred']} fa {s['fa']}"
                                 f" (dog {s['fa_dog']} box {s['fa_box']} none {s['fa_none']})")
                print(line)


if __name__ == "__main__":
    main()
