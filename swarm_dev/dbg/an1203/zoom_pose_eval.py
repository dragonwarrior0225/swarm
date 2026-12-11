"""Zoom net recall on recorded close-ups by the man's pose (box shape) and size: the agent's own pick (the most
confident person box near the centre) at report grade (IoU >= .5 with him) and any person box (IoU >= .3).
  python zoom_pose_eval.py MODEL_ONNX "GLOB[,GLOB]" [night|day|all] [MAX_FILES]"""
import sys, glob, gzip, pickle, random, math
import numpy as np, onnxruntime as ort

STRIDE = 4


def decode(out, n_cls=4, thresh=0.2, topk=20):
    hm = 1.0 / (1.0 + np.exp(-out[:n_cls]))
    pad = np.pad(hm, ((0, 0), (1, 1), (1, 1)))
    mx = np.max(np.stack([pad[:, dy:dy + hm.shape[1], dx:dx + hm.shape[2]] for dy in range(3) for dx in range(3)]), 0)
    cs, ys, xs = np.nonzero((hm == mx) & (hm >= thresh))
    sc = hm[cs, ys, xs]
    res = []
    for i in np.argsort(-sc)[:topk]:
        c, y, x = cs[i], ys[i], xs[i]
        bw, bh = math.exp(out[n_cls, y, x]), math.exp(out[n_cls + 1, y, x])
        ox, oy = 1 / (1 + math.exp(-out[n_cls + 2, y, x])), 1 / (1 + math.exp(-out[n_cls + 3, y, x]))
        cx, cy = (x + ox) * STRIDE, (y + oy) * STRIDE
        res.append((int(c), float(sc[i]), cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
    return res


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


model, pattern = sys.argv[1], sys.argv[2]
import os
ANY_IN = os.environ.get("ANY_IN", "0") == "1"
when = sys.argv[3] if len(sys.argv) > 3 else "all"
cap = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
so = ort.SessionOptions(); so.intra_op_num_threads = 8
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)}); random.Random(5).shuffle(files); files = files[:cap]
SH = ("upright", "squat", "flat")
SZ = ((0, 60), (60, 120), (120, 999))
THR = (0.45, 0.6)
tot, pick, anyb = {}, {}, {}
n_frames = 0
for f in files:
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:
        continue
    night = d["result"]["night"]
    if when != "all" and night != (when == "night"):
        continue
    for x in d["frames"]:
        if x["image"] != "zoom":
            continue
        n_frames += 1
        img = np.asarray(x["img"])
        H, W = img.shape[:2]
        dets = decode(sess.run(None, {"x": np.ascontiguousarray((img.astype(np.float32) / 255.0).transpose(2, 0, 1)[None])})[0][0])
        persons = [q for q in dets if q[0] == 0]
        near = [q for q in persons if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
        best = max(near, key=lambda q: q[1], default=None)
        for l in x["labels"]:
            if l[0] != "thief" or not (l[6] or ANY_IN):
                continue
            box = l[2:6]
            cxl, cyl = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if math.hypot(cxl - W / 2, cyl - H / 2) > 0.25 * W:
                continue   # only the man the shot was aimed at
            w, h = box[2] - box[0], box[3] - box[1]
            big = max(w, h)
            sz = next((s for s in SZ if s[0] <= big < s[1]), None)
            sh = SH[0] if h > 1.5 * w else (SH[2] if w > 1.3 * h else SH[1])
            k = (sh, sz)
            tot[k] = tot.get(k, 0) + 1
            for t in THR:
                ok = best is not None and best[1] >= t and iou(best[2:], box) >= 0.5
                pick[(k, t)] = pick.get((k, t), 0) + int(ok)
                ok2 = any(q[1] >= t and iou(q[2:], box) >= 0.3 for q in persons)
                anyb[(k, t)] = anyb.get((k, t), 0) + int(ok2)
print(model, when, "zoom frames", n_frames)
for sh in SH:
    for sz in SZ:
        k = (sh, sz); n = tot.get(k, 0)
        if n:
            print(f"  {sh:8s} {sz[0]:3d}-{sz[1]:3d} px  n {n:5d}  " + "  ".join(
                f"p>={t}: report-grade {100 * pick[(k, t)] / n:5.1f}%  any {100 * anyb[(k, t)] / n:5.1f}%" for t in THR))
