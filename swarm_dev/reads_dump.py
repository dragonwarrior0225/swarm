"""Every close-up the agent read in the collect62 runs, with what a given zoom network and look network make of it and
the truth (development only). The input of replay.py, which replays report policies seed by seed and counts mistakes.

Per read: the strongest detection near the centre and the strongest person (score, box), the dog score near the centre,
the look vector of the person box (any look network, its own crop size), which thief the box is on (IoU >= 0.5) and
whether he stood inside the fence, the agent's placed position, signed distance to the fence, track, time.
Per seed: threats, night, fence.

  python reads_dump.py OUT.pkl ZOOM_ONNX REID_ONNX [REID_H REID_W]
"""
import contextlib
import glob
import gzip
import io
import json
import math
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from det import decode, iou  # noqa: E402

LOGS = {"c62": f"{ROOT}/logs/collect_c62.jsonl", "c62_val": f"{ROOT}/logs/collect_c62_val.jsonl"}
CENTRE_SHARE = 0.25
OUT, ZOOM, REID = sys.argv[1], sys.argv[2], sys.argv[3]
RH, RW = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (96, 48)
FENCES = f"{ROOT}/seedpool/fences.json"


def fence_of(seed):
    from swarm.constants import SIM_DT
    from swarm.utils.env_factory import make_env_with_initial_obs
    from swarm.challenge_families.solar_patrol.task import solar_patrol_task
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=int(seed), sim_dt=SIM_DT))
    sm = np.asarray(obs["site_map"], dtype=float)
    c = int(round(sm[0]))
    f = sm[1:1 + 2 * c].reshape(c, 2).tolist()
    env.close()
    return str(seed), f


def signed_fence(fence, xy):
    a = np.asarray(fence)
    b = np.roll(a, -1, axis=0)
    x, y = xy
    cross = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(b[:, 1] - a[:, 1] == 0, 1e-9, b[:, 1] - a[:, 1]))
    inside = cross.sum() % 2 == 1
    ab = b - a
    rel = np.array([x, y])[None, :] - a
    t = np.clip((rel * ab).sum(1) / (ab * ab).sum(1), 0, 1)
    d = float(np.min(np.linalg.norm(rel - t[:, None] * ab, axis=1)))
    return d if inside else -d


def sessions():
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    return (ort.InferenceSession(ZOOM, so, providers=["CPUExecutionProvider"]),
            ort.InferenceSession(REID, so, providers=["CPUExecutionProvider"]))


def embed(reid, img_u8, box):
    import cv2
    h, w = img_u8.shape[:2]
    l, t, r, b = max(0, int(box[0])), max(0, int(box[1])), min(w, int(box[2])), min(h, int(box[3]))
    if r - l < 6 or b - t < 12:
        return None
    small = cv2.resize(np.ascontiguousarray(img_u8[t:b, l:r]), (RW, RH), interpolation=cv2.INTER_AREA)
    x = np.ascontiguousarray(small.astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
    return np.asarray(reid.run(None, {"x": x})[0][0], dtype=np.float32)


def one_seed(args):
    ds, rec, fence = args
    path = f"{ROOT}/data/{ds}/seed_{rec['seed']}.pkl.gz"
    if not os.path.exists(path):
        return None
    with gzip.open(path, "rb") as fh:
        d = pickle.load(fh)
    zooms = {f["decision"]: f for f in d["frames"] if f["image"] == "zoom"}
    zoom, reid = sessions()
    reads = []
    for a in rec["agent_reads"]:
        fr = zooms.get(a["n"] - 1)
        if fr is None:
            continue
        img = fr["img"].astype(np.float32) / 255.0
        H, W = img.shape[:2]
        dets = decode(zoom.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0], thresh=0.1)
        near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < CENTRE_SHARE * W]
        best = max(near, key=lambda q: q[1]) if near else None
        person = max((q for q in near if q[0] == 0), key=lambda q: q[1], default=None)
        dog = max((q[1] for q in near if q[0] == 1), default=0.0)
        p = person[1] if person is not None else 0.0
        who, inside, iou_best = None, False, 0.0
        emb = None
        if person is not None:
            thieves = [l for l in fr["labels"] if l[0] == "thief"]
            m = max(((iou(person[2:], l[2:6]), l) for l in thieves), default=(0.0, None), key=lambda z: z[0])
            iou_best = m[0]
            if m[0] >= 0.5:
                who, inside = int(m[1][1]), bool(m[1][6])
            elif m[0] > 0.1:
                who = "badbox"
            elif any(l[0] == "dog" and iou(person[2:], l[2:6]) > 0.1 for l in fr["labels"]):
                who = "dog"
            else:
                who = "none"
            if p >= 0.3:
                emb = embed(reid, fr["img"], person[2:])
        reads.append(dict(n=a["n"], t=a["t"], track=a["track"], xy=a["xy"], p=round(float(p), 4),
                          best_is_person=bool(best is not None and best[0] == 0), dog=round(float(dog), 4),
                          box=None if person is None else [round(float(v), 1) for v in person[2:]],
                          who=who, inside=inside, iou=round(float(iou_best), 3), wide=a.get("wide"),
                          fence_m=round(signed_fence(fence, a["xy"]), 2) if fence else None,
                          emb=None if emb is None else emb.astype(np.float16)))
    # every thief of the seed (threats count the men who were ever a threat)
    return dict(seed=rec["seed"], ds=ds, night=bool(rec["night"]), threats=int(rec["threats"]), reads=reads)


def main():
    jobs = []
    for ds, log in LOGS.items():
        for line in open(log):
            rec = json.loads(line)
            reads = rec.get("agent_reads")
            if not reads or not all(isinstance(r.get("reported_tracks"), list) for r in reads):
                continue
            if any(r["reported_tracks"] and not isinstance(r["reported_tracks"][0], list) for r in reads):
                continue
            jobs.append((ds, rec))
    fences = json.load(open(FENCES)) if os.path.exists(FENCES) else {}
    todo = [rec["seed"] for _ds, rec in jobs if str(rec["seed"]) not in fences]
    if todo:
        with Pool(24) as pool:
            fences.update(dict(pool.map(fence_of, todo, chunksize=1)))
        json.dump(fences, open(FENCES, "w"))
    with Pool(24) as pool:
        out = [r for r in pool.map(one_seed, [(ds, rec, fences.get(str(rec["seed"]))) for ds, rec in jobs], chunksize=1)
               if r is not None]
    pickle.dump(out, open(OUT, "wb"))
    n = sum(len(s["reads"]) for s in out)
    print(f"{len(out)} seeds, {n} reads, threats {sum(s['threats'] for s in out)}")


if __name__ == "__main__":
    main()
