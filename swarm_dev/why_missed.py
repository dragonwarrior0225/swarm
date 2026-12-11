"""Why men are never confirmed, from the collect62 patrols (development only).

For every thief of every recorded seed: the main-camera frames that showed him inside the fence in the feed the agent
detects on (thermal at night, colour by day; at night the agent's colour frames are counted apart), whether the
agent's wide detector found him there (IoU >= 0.3 at the zoom-request score 0.35, inside the part of the frame the
agent reads), whether the agent zoomed on him (its own close-ups whose person box is his) and the best close-up score.
Each man is put in the first stage that failed.

  python why_missed.py DUMP.pkl DAY_ONNX NIGHT_ONNX
"""
import collections
import gzip
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from det import decode, iou  # noqa: E402

DUMP, DAY, NIGHT = sys.argv[1], sys.argv[2], sys.argv[3]
CAND = 0.35
DAY_MIN_V = 0.33


def one(seed):
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    path = f"{ROOT}/data/{seed['ds']}/seed_{seed['seed']}.pkl.gz"
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    night = seed["night"]
    net = ort.InferenceSession(NIGHT if night else DAY, so, providers=["CPUExecutionProvider"])
    det_feed = "thermal" if night else "colour"
    men = collections.defaultdict(lambda: dict(in_feed=0, in_other=0, det=0, hmax=0.0, zoomed=0, best_p=0.0))
    for f in d["frames"]:
        if f["image"] != "feed":
            continue
        thieves = [l for l in f["labels"] if l[0] == "thief" and l[6] and (l[5] - l[3]) >= 4]
        if not thieves:
            continue
        if f["feed"] != det_feed:
            for l in thieves:
                men[l[1]]["in_other"] += 1
            continue
        img = f["img"].astype(np.float32) / 255.0
        x = np.ascontiguousarray(img.transpose(2, 0, 1)[None] if img.ndim == 3 else img[None, None])
        dets = [q for q in decode(net.run(None, {"x": x})[0][0], thresh=CAND) if q[0] == 0]
        H = img.shape[0]
        if not night:
            dets = [q for q in dets if (q[3] + q[5]) / 2.0 >= DAY_MIN_V * H]
        for l in thieves:
            m = men[l[1]]
            m["in_feed"] += 1
            m["hmax"] = max(m["hmax"], float(l[5] - l[3]))
            if any(iou(q[2:], l[2:6]) >= 0.3 for q in dets):
                m["det"] += 1
    for r in seed["reads"]:
        if isinstance(r["who"], int):
            m = men[r["who"]]
            m["zoomed"] += 1
            if r["inside"] and r["best_is_person"]:
                m["best_p"] = max(m["best_p"], r["p"])
    return seed["seed"], night, seed["threats"], dict(men)


def main():
    seeds = pickle.load(open(DUMP, "rb"))
    with Pool(24) as pool:
        res = pool.map(one, seeds, chunksize=1)
    c = collections.Counter()
    for _s, night, threats, men in res:
        tag = "N" if night else "D"
        for k in range(threats):
            m = men.get(k, dict(in_feed=0, in_other=0, det=0, hmax=0.0, zoomed=0, best_p=0.0))
            if m["best_p"] >= 0.45:
                stage = "confirmed (p >= 0.45)"
            elif m["zoomed"]:
                stage = "zoomed, close-up score < 0.45"
            elif m["det"]:
                stage = "detected in the wide frame, never zoomed"
            elif m["in_feed"]:
                stage = "in the detection feed, never detected"
            elif m["in_other"]:
                stage = "only in the other feed (night colour)"
            else:
                stage = "never in a main frame inside"
            c[(tag, stage)] += 1
    for night in ("D", "N"):
        tot = sum(v for k, v in c.items() if k[0] == night)
        print(f"{'day' if night == 'D' else 'night'}: {tot} men")
        for k in sorted(c):
            if k[0] == night:
                print(f"   {k[1]:45} {c[k]:4d}  ({c[k] / tot:.1%})")


if __name__ == "__main__":
    main()
