"""Wide-frame detector recall by thief box height (and false person detections), several models on the same frames.
  python dbg/size_eval.py 'data/c62_val/*.pkl.gz' colour night MODEL_ONNX..."""
import sys, glob, gzip, pickle, math
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev/dbg")
STRIDE = 4
def decode(out, n_cls=4, thresh=0.25, topk=40):
    hm = 1.0 / (1.0 + np.exp(-out[:n_cls]))
    pad = np.pad(hm, ((0, 0), (1, 1), (1, 1)))
    mx = np.max(np.stack([pad[:, dy:dy + hm.shape[1], dx:dx + hm.shape[2]] for dy in range(3) for dx in range(3)]), 0)
    cs, ys, xs = np.nonzero((hm == mx) & (hm >= thresh)); sc = hm[cs, ys, xs]; res = []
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
pattern, feed, when, models = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
so = ort.SessionOptions(); so.intra_op_num_threads = 4
S = [ort.InferenceSession(m, so, providers=["CPUExecutionProvider"]) for m in models]
bins = ("6-10", "10-14", "14-20", "20-30", "30+")
stats = {m: {(b, t): [0, 0] for b in bins for t in (0.4, 0.5)} for m in models}; fp = {m: {0.4: 0, 0.5: 0} for m in models}; nfr = 0
for f in sorted(glob.glob(pattern)):
    with gzip.open(f, "rb") as fh: d = pickle.load(fh)
    if when != "all" and d["result"]["night"] != (when == "night"): continue
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != feed: continue
        img = x["img"]; img = img.astype(np.float32) / 255.0 if img.dtype == np.uint8 else img
        nfr += 1
        th = [l for l in x["labels"] if l[0] == "thief" and l[6]]
        inp = np.ascontiguousarray(np.asarray(img, dtype=np.float32).transpose(2, 0, 1)[None])
        for m, s in zip(models, S):
            P = [q for q in decode(s.run(None, {"x": inp})[0][0]) if q[0] == 0]
            for t in (0.4, 0.5):
                for l in th:
                    h = l[5] - l[3]; b = "6-10" if h < 10 else "10-14" if h < 14 else "14-20" if h < 20 else "20-30" if h < 30 else "30+"
                    st = stats[m][(b, t)]; st[0] += 1; st[1] += int(any(q[1] >= t and iou(q[2:], l[2:6]) >= 0.3 for q in P))
                fp[m][t] += sum(1 for q in P if q[1] >= t and not any(iou(q[2:], l[2:6]) > 0.1 for l in x["labels"] if l[0] == "thief"))
    del d
print(nfr, "frames")
for m in models:
    for t in (0.4, 0.5):
        print(m.split("/")[-2], "th", t, " ".join(f"{b}: {stats[m][(b, t)][1]}/{stats[m][(b, t)][0]}" for b in bins), "| false", fp[m][t])
