"""Night/day close-up threshold sweep: centred thieves confirmed (a person box >= thr with IoU >= 0.4 on him) and false
confirmations (a centred person box >= thr on no thief).  python dbg/zoom_thr_eval.py MODEL_ONNX night|day"""
import sys, glob, gzip, pickle, math, collections
import numpy as np
import onnxruntime as ort
STRIDE = 4


def decode(out, n_cls=4, thresh=0.25, topk=20):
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
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"])
when = sys.argv[2]
TH = (0.45, 0.5, 0.55, 0.6, 0.65)
hit = collections.Counter(); fa = collections.Counter(); nthief = 0
for f in sorted(glob.glob("data/c62_val/*.pkl.gz") + glob.glob("data/genz_val/*.pkl.gz")):
    d = pickle.load(gzip.open(f))
    for x in d["frames"]:
        if x.get("image") != "zoom" or bool(x.get("night")) != (when == "night"):
            continue
        img = x["img"]
        if img.dtype == np.uint8:
            img = img.astype(np.float32) / 255.0
        H, W = img.shape[:2]
        thieves = [l for l in x["labels"] if l[0] == "thief" and math.hypot((l[2] + l[4]) / 2 - W / 2, (l[3] + l[5]) / 2 - H / 2) < 0.25 * W and (l[5] - l[3]) >= 8]
        nthief += len(thieves) > 0
        out = sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0]
        dets = [q for q in decode(out) if q[0] == 0 and math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
        best = max(dets, key=lambda q: q[1], default=None)
        if best is None:
            continue
        allthief = [l for l in x["labels"] if l[0] == "thief"]
        good = any(iou(best[2:], l[2:6]) >= 0.4 for l in allthief)
        for t in TH:
            if best[1] >= t:
                if good and thieves:
                    hit[t] += 1
                elif not good:
                    fa[t] += 1
print(when, "frames with a centred thief", nthief)
for t in TH:
    print(f"  thr {t}: hit {hit[t]} false {fa[t]}")
