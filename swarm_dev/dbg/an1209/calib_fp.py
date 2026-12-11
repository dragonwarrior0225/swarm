"""Dump the night net's person detections on labelled thermal frames, for matching two nets' false-box rates (dev only).

  python dbg/an1209/calib_fp.py MODEL_ONNX "GLOB[,GLOB]" OUT_NPZ [MAX_FILES]

Per detection (class person, score >= 0.2, after the patrol's twin filter at 0.45 against person and dog boxes):
score, kind (1 = a thief's box, IoU >= 0.5; 2 = on a dog/other label, IoU >= 0.2; 0 = on nothing; -1 = in between),
the thief's box height for kind 1. Per thief: box height and best score of a matching detection (0 if none).
"""
import glob, gzip, pickle, sys, random
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev")
from det import decode

model, pattern, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
cap = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
random.Random(3).shuffle(files); files = files[:cap]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def twin(dets, thr=0.45):
    kept = []
    for q in sorted(dets, key=lambda q: -q[1]):
        if any(iou(k[2:6], q[2:6]) > thr for k in kept):
            continue
        kept.append(q)
    return kept


D, T = [], []
frames = 0
for f in files:
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:  # noqa: BLE001
        continue
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != "thermal" or not x.get("night", d.get("result", {}).get("night", True)):
            continue
        frames += 1
        img = np.asarray(x["img"], dtype=np.float32) / 255.0
        if img.ndim == 2:
            img = img[:, :, None]
        out = sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0]
        dets = [q for q in twin([q for q in decode(out) if q[0] in (0, 1) and q[1] >= 0.2]) if q[0] == 0]
        th = [l for l in x["labels"] if l[0] == "thief"]
        ot = [l for l in x["labels"] if l[0] != "thief"]
        for l in th:
            T.append((l[5] - l[3], max((q[1] for q in dets if iou(q[2:6], l[2:6]) >= 0.5), default=0.0)))
        for q in dets:
            mt = max(((iou(q[2:6], l[2:6]), l[5] - l[3]) for l in th), default=(0.0, 0.0))
            mo = max((iou(q[2:6], l[2:6]) for l in ot), default=0.0)
            kind = 1 if mt[0] >= 0.5 else (2 if mo >= 0.2 and mt[0] < 0.2 else (0 if mt[0] < 0.2 else -1))
            D.append((q[1], kind, mt[1] if kind == 1 else 0.0))
np.savez(out_path, det=np.asarray(D, dtype=np.float32).reshape(-1, 3), thief=np.asarray(T, dtype=np.float32).reshape(-1, 2),
         frames=frames)
print(model, "frames", frames, "dets", len(D), "thieves", len(T))
