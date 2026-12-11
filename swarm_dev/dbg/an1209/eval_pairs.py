"""Close pairs of men in rendered thermal frames: how often the night detector gives BOTH their boxes (dev only).

  python dbg/an1209/eval_pairs.py MODEL_ONNX "GLOB[,GLOB]" [MAX_FILES] [THERMAL_FEED_NAME]

A pair = two thieves both >= 14 px tall whose judge boxes touch or overlap (or are within GAP px). Found = two different
detections, each IoU >= 0.5 with its man, score >= 0.3 (the patrol's N_CAND), after the patrol's same-class twin filter
(IoU > 0.45). Decoder variants: peak window 3x3 (as shipped), plus-shaped, and 3x3 with a second pass for weaker peaks.
Also the single-man recall (men with no other thief within GAP px) so a variant cannot buy pairs with lone men.
"""
import glob, gzip, pickle, sys, random, math, collections
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev")
from det import decode, STRIDE

model, pattern = sys.argv[1], sys.argv[2]
cap = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
FEED = sys.argv[4] if len(sys.argv) > 4 else "thermal"
GAP = 4.0
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
random.Random(3).shuffle(files); files = files[:cap]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def gap(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2])); dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def decode_v(out, kind, thresh=0.25, topk=20, n_cls=4):
    hm = 1.0 / (1.0 + np.exp(-out[:n_cls]))
    pad = np.pad(hm, ((0, 0), (1, 1), (1, 1)))
    if kind == "plus":
        offs = [(1, 1), (0, 1), (2, 1), (1, 0), (1, 2)]
    else:
        offs = [(dy, dx) for dy in range(3) for dx in range(3)]
    mx = np.max(np.stack([pad[:, dy:dy + hm.shape[1], dx:dx + hm.shape[2]] for dy, dx in offs]), 0)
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


def twin(dets, thr=0.45):
    dets = sorted(dets, key=lambda q: -q[1]); kept = []
    for q in dets:
        if q[1] < 0.3:
            continue
        if any(iou(k[2:6], q[2:6]) > thr and k[0] == q[0] for k in kept):
            continue
        if any(iou(k[2:6], q[2:6]) > thr for k in kept):
            continue
        kept.append(q)
    return kept


KINDS = ["3x3"]
TWINS = [0.45, 0.6]
pairs = collections.Counter(); both = collections.Counter(); one = collections.Counter()
lone = collections.Counter(); lone_f = collections.Counter(); fp = collections.Counter(); dup = collections.Counter(); frames = 0
for f in files:
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:  # noqa: BLE001
        continue
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != FEED or not x.get("night"):
            continue
        th = [l for l in x["labels"] if l[0] == "thief" and (l[5] - l[3]) >= 14]
        if not th:
            continue
        frames += 1
        img = np.asarray(x["img"], dtype=np.float32) / 255.0
        if img.ndim == 2:
            img = img[:, :, None]
        out = sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0]
        allth = [l for l in x["labels"] if l[0] == "thief"]
        for kind in KINDS:
            raw = [q for q in decode_v(out, kind) if q[0] in (0, 1)]
            for tw in TWINS:
                dets = [q for q in twin(raw, tw) if q[0] == 0]
                key = (kind, tw)
                for i in range(len(th)):
                    a = th[i][2:6]
                    if all(gap(a, l[2:6]) > GAP for l in allth if l is not th[i]):
                        lone[key] += 1
                        lone_f[key] += int(any(iou(q[2:6], a) >= 0.5 for q in dets))
                        dup[key] += int(sum(iou(q[2:6], a) >= 0.3 for q in dets) >= 2)
                    for j in range(i + 1, len(th)):
                        b = th[j][2:6]
                        if gap(a, b) > GAP:
                            continue
                        k = "overlap>0.2" if iou(a, b) > 0.2 else ("overlap" if iou(a, b) > 0 else "touch")
                        pairs[(key, k)] += 1
                        ma = [n for n, q in enumerate(dets) if iou(q[2:6], a) >= 0.5]
                        mb = [n for n, q in enumerate(dets) if iou(q[2:6], b) >= 0.5]
                        ok = any(p != q for p in ma for q in mb)
                        both[(key, k)] += int(ok)
                        one[(key, k)] += int(bool(ma or mb) and not ok)
                for q in dets:
                    if max((iou(q[2:6], l[2:6]) for l in x["labels"]), default=0.0) < 0.2:
                        fp[key] += 1
print(model, "frames with a man >= 14 px:", frames)
for kind in KINDS:
    for tw in TWINS:
        key = (kind, tw)
        s = f"  {kind:5s} twin {tw:.2f} | lone men {lone_f[key]}/{lone[key]} = {100 * lone_f[key] / max(1, lone[key]):5.1f}% split in two {dup[key]} | false boxes {fp[key]} |"
        for k in ("touch", "overlap", "overlap>0.2"):
            n = pairs[(key, k)]
            s += f" {k} {n}: both {100 * both[(key, k)] / max(1, n):4.1f}% one {100 * one[(key, k)] / max(1, n):4.1f}% |"
        print(s)
