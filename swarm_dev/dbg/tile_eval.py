"""Night colour (or any wide) detector recall on small men: the whole frame as the agent runs it, against the same
frame cut into tiles upscaled 2x (upper half only, or all four).
  python dbg/tile_eval.py MODEL_ONNX 'data/c62_val/*.pkl.gz' colour night [MAXSEEDS]"""
import sys, math, glob, gzip, pickle, time
import numpy as np
import cv2
import onnxruntime as ort

STRIDE = 4


def decode(out, n_cls=4, thresh=0.25, topk=40):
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


so = ort.SessionOptions(); so.intra_op_num_threads = 2; so.inter_op_num_threads = 1
sess = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"])
feed, when = sys.argv[3], sys.argv[4]
maxseeds = int(sys.argv[5]) if len(sys.argv) > 5 else 999
T = []


def run(img):
    x = np.ascontiguousarray(np.asarray(img, dtype=np.float32).transpose(2, 0, 1)[None])
    t0 = time.time()
    out = sess.run(None, {"x": x})[0][0]
    T.append(time.time() - t0)
    return decode(out)


def tiles(img, which):
    H, W = img.shape[:2]
    h2, w2 = H // 2, W // 2
    res = []
    spots = [(0, 0), (0, w2)] if which == "top" else [(0, 0), (0, w2), (h2, 0), (h2, w2)]
    for y0, x0 in spots:
        up = cv2.resize(img[y0:y0 + h2, x0:x0 + w2], (W, H), interpolation=cv2.INTER_LINEAR)
        for d in run(up):
            res.append((d[0], d[1], x0 + d[2] / 2, y0 + d[3] / 2, x0 + d[4] / 2, y0 + d[5] / 2))
    return res


def merged(a, b):
    """Union of two detection lists, dropping a b-box that overlaps an a-box of the same class (keep the higher score)."""
    out = list(a)
    for d in b:
        hit = [i for i, e in enumerate(out) if e[0] == d[0] and iou(e[2:], d[2:]) > 0.3]
        if not hit:
            out.append(d)
        else:
            i = hit[0]
            if d[1] > out[i][1]:
                out[i] = d
    return out


stats = {}
fp = {}
nfr = 0
seeds = 0
for f in sorted(glob.glob(sys.argv[2])):
    with gzip.open(f, "rb") as fh:
        d = pickle.load(fh)
    night = d["result"]["night"]
    if when != "all" and night != (when == "night"):
        continue
    seeds += 1
    if seeds > maxseeds:
        break
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != feed:
            continue
        img = x["img"]
        if img.dtype == np.uint8:
            img = img.astype(np.float32) / 255.0
        nfr += 1
        thieves = [l for l in x["labels"] if l[0] == "thief" and l[6]]
        others = [l for l in x["labels"] if l[0] != "thief"]
        base = run(img)
        top = tiles(img, "top")
        allt = tiles(img, "all")
        variants = {"base": base, "base+top": merged(base, top), "base+all": merged(base, allt)}
        for name, dets in variants.items():
            P = [q for q in dets if q[0] == 0]
            for thr in (0.5, 0.4):
                hitb = set()
                for l in thieves:
                    h = l[5] - l[3]
                    hb = "6-10" if h < 10 else "10-14" if h < 14 else "14-20" if h < 20 else "20-30" if h < 30 else "30+"
                    ok = any(q[1] >= thr and iou(q[2:], l[2:6]) >= 0.3 for q in P)
                    k = (name, thr, hb)
                    s = stats.setdefault(k, [0, 0]); s[0] += 1; s[1] += int(ok)
                # false person detections: >= thr, overlapping no thief at all
                nf = sum(1 for q in P if q[1] >= thr and not any(iou(q[2:], l[2:6]) > 0.1 for l in x["labels"] if l[0] == "thief"))
                fp[(name, thr)] = fp.get((name, thr), 0) + nf
    del d
print(f"{seeds - (1 if seeds > maxseeds else 0)} seeds, {nfr} frames, detector ms median {1000 * np.median(T):.1f}")
for name in ("base", "base+top", "base+all"):
    for thr in (0.5, 0.4):
        row = " ".join(f"{hb}: {stats.get((name, thr, hb), [0, 0])[1]}/{stats.get((name, thr, hb), [0, 0])[0]}"
                       f" ({stats.get((name, thr, hb), [0, 1])[1] / max(1, stats.get((name, thr, hb), [0, 0])[0]):.2f})"
                       for hb in ("6-10", "10-14", "14-20", "20-30", "30+"))
        print(f"{name:9s} thr {thr}: {row} | false {fp[(name, thr)]}")
