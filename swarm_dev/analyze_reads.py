"""The agent's own close-up decisions in the collect62 runs, each set against the truth (development only).

For every close-up the agent read (logged by collect62 as agent_reads), the person box the agent's zoom network
drew is found again on the recorded frame and matched to the labels: which thief it is (IoU >= 0.5 with his body
box), whether he stood inside the fence, or a bad box / no one. The reports the agent decided (suppressed in the
collection) are replayed in order, so each later decision knows which men the agent already counted as reported, and
whether a report would have been valid, a repeat, not_threat or no_object.

Writes one JSON line per read with a person at or above FUSE_EACH (0.45), with the features a same-man rule can use:
distance and time to every man the agent counted as reported, the look (re-id) distance to each, and the truth.

  python analyze_reads.py OUT.jsonl [ZOOM_ONNX] [REID_ONNX]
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

ROOT = os.path.dirname(os.path.abspath(__file__))
LOGS = {"c62": f"{ROOT}/logs/collect_c62.jsonl", "c62_val": f"{ROOT}/logs/collect_c62_val.jsonl"}
CENTRE_SHARE = 0.25
FUSE_EACH = 0.45
ZOOM = sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/v19/model_zoom.onnx"
REID = sys.argv[3] if len(sys.argv) > 3 else f"{ROOT}/v19/model_reid.onnx"


def sessions():
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    return (ort.InferenceSession(ZOOM, so, providers=["CPUExecutionProvider"]),
            ort.InferenceSession(REID, so, providers=["CPUExecutionProvider"]))


def embed(reid, img, box):
    import cv2
    h, w = img.shape[:2]
    l, t, r, b = max(0, int(box[0])), max(0, int(box[1])), min(w, int(box[2])), min(h, int(box[3]))
    if r - l < 6 or b - t < 12:
        return None
    crop = np.ascontiguousarray(img[t:b, l:r])
    small = cv2.resize(crop, (48, 96), interpolation=cv2.INTER_AREA)
    x = np.ascontiguousarray(small.astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
    return np.asarray(reid.run(None, {"x": x})[0][0], dtype=np.float32)


def one_seed(args):
    ds, rec = args
    path = f"{ROOT}/data/{ds}/seed_{rec['seed']}.pkl.gz"
    if not os.path.exists(path):
        return []
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    zooms = {f["decision"]: f for f in d["frames"] if f["image"] == "zoom"}
    zoom, reid = sessions()
    reported = {}          # track index -> thief id (or a tag for a report on no thief), in the agent's report order
    track_embs = {}        # track index -> list of look vectors from its reads (recomputed, consistent)
    out = []
    for a in rec["agent_reads"]:
        fr = zooms.get(a["n"] - 1)
        if fr is None:
            continue
        img = fr["img"].astype(np.float32) / 255.0
        H, W = img.shape[:2]
        dets = decode(zoom.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0], thresh=0.1)
        near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < CENTRE_SHARE * W]
        person = max((q for q in near if q[0] == 0), key=lambda q: q[1], default=None)
        best = max(near, key=lambda q: q[1]) if near else None
        if person is None or person[1] < FUSE_EACH:
            continue
        thieves = [l for l in fr["labels"] if l[0] == "thief"]
        m = max(((iou(person[2:], l[2:6]), l) for l in thieves), default=(0.0, None), key=lambda z: z[0])
        if m[0] >= 0.5:
            who, inside = int(m[1][1]), bool(m[1][6])
        elif m[0] > 0.1:
            who, inside = "badbox", False
        elif any(l[0] == "dog" and iou(person[2:], l[2:6]) > 0.1 for l in fr["labels"]):
            who, inside = "dog", False
        else:
            who, inside = "none", False
        emb = embed(reid, fr["img"], person[2:])
        if emb is not None:
            track_embs.setdefault(a["track"], []).append(emb)
        others = []
        for i, x, y, last_n, runner in a["reported_tracks"]:
            de = [float(np.sum((emb - e) ** 2)) for e in track_embs.get(i, [])] if emb is not None else []
            others.append(dict(track=i, dist=round(math.hypot(a["xy"][0] - x, a["xy"][1] - y), 1),
                               dt=round((a["agent_n"] - last_n) / 10.0, 1) if last_n >= 0 else None, runner=runner,
                               reid=round(min(de), 3) if de else None, who=reported.get(i)))
        already = set(v for v in reported.values() if isinstance(v, int))
        if isinstance(who, int):
            truth = "repeat" if who in already else ("valid" if inside else "not_threat")
        else:
            truth = "no_object"
        out.append(dict(seed=rec["seed"], night=rec["night"], t=a["t"], track=a["track"], xy=a["xy"], p=round(person[1], 3),
                        best_is_person=bool(best is not None and best[0] == 0), who=who, inside=inside, truth=truth,
                        reported_by_agent=bool(a.get("report")), deferred=bool(a.get("deferred")), zooms=a["zooms"],
                        n_reported=len(a["reported_tracks"]), others=others, threats=rec["threats"],
                        crew=len({l[1] for f in zooms.values() for l in f["labels"] if l[0] == "thief"})))
        if a.get("report"):
            reported[a["track"]] = who if isinstance(who, int) else f"{who}@{a['track']}"
    return out


def main():
    jobs = []
    for ds, log in LOGS.items():
        if not os.path.exists(log):
            continue
        for line in open(log):
            rec = json.loads(line)
            reads = rec.get("agent_reads")
            if not reads or not all(isinstance(r.get("reported_tracks"), list) for r in reads):
                continue
            if any(r["reported_tracks"] and not isinstance(r["reported_tracks"][0], list) for r in reads):
                continue
            jobs.append((ds, rec))
    with Pool(min(24, max(1, len(jobs)))) as pool:
        parts = pool.map(one_seed, jobs, chunksize=1)
    rows = [r for p in parts for r in p]
    with open(sys.argv[1], "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    import collections
    c = collections.Counter((r["reported_by_agent"], r["truth"]) for r in rows)
    print(f"{len(jobs)} seeds, {len(rows)} reads with a person >= {FUSE_EACH}")
    for k in sorted(c, key=str):
        print("  reported" if k[0] else "  held   ", k[1], c[k])


if __name__ == "__main__":
    main()
