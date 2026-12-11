"""How tight are the zoom net's person boxes on recorded zoom frames, and does a second look on an upscaled crop
around the first box make them tighter?  python dbg/zoom_box_eval.py MODEL_ONNX 'data/c62_val/*.pkl.gz' [day|night]"""
import sys, math, glob, gzip, pickle
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import cv2
import onnxruntime as ort

STRIDE = 4
CLASSES = ("person", "dog", "vehicle", "bird")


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


sess = ort.InferenceSession(sys.argv[1], providers=["CPUExecutionProvider"])
when = sys.argv[3] if len(sys.argv) > 3 else "all"


def run(img):
    x = np.ascontiguousarray(np.asarray(img, dtype=np.float32).transpose(2, 0, 1)[None])
    return decode(sess.run(None, {"x": x})[0][0])


def centre_person(dets, W, H):
    near = [d for d in dets if math.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < 0.25 * W and d[0] == 0]
    return max(near, key=lambda d: d[1], default=None)


def refine(img, box, k=2.0, ctx=1.6):
    """A window of 1/k of the frame around the box centre, upscaled k times to the frame's size, detected again; the
    person box best overlapping the first, mapped back."""
    H, W = img.shape[:2]
    l, t, r, b = box
    cx, cy = (l + r) / 2, (t + b) / 2
    ch, cw = int(H / k), int(W / k)
    x0 = int(min(max(0, cx - cw / 2), W - cw)); y0 = int(min(max(0, cy - ch / 2), H - ch))
    if (b - t) > ch * 0.8:
        return None
    crop = img[y0:y0 + ch, x0:x0 + cw]
    up = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
    dets = [d for d in run(up) if d[0] == 0]
    if not dets:
        return None
    sx, sy = cw / W, ch / H
    mapped = [(d[1], (x0 + d[2] * sx, y0 + d[3] * sy, x0 + d[4] * sx, y0 + d[5] * sy)) for d in dets]
    best = max(mapped, key=lambda m: iou(m[1], box) + 0.01 * m[0])
    return best[1] if iou(best[1], box) > 0.3 else None


rows = []
for f in sorted(glob.glob(sys.argv[2])):
    with gzip.open(f, "rb") as fh:
        d = pickle.load(fh)
    night = d["result"]["night"]
    if when != "all" and night != (when == "night"):
        continue
    for x in d["frames"]:
        if x["image"] != "zoom":
            continue
        img = x["img"]
        if img.dtype == np.uint8:
            img = img.astype(np.float32) / 255.0
        H, W = img.shape[:2]
        thieves = [l for l in x["labels"] if l[0] == "thief"]
        if not thieves:
            continue
        p = centre_person(run(img), W, H)
        if p is None:
            continue
        box = p[2:]
        truth = max(thieves, key=lambda l: iou(box, l[2:6]))
        tb = truth[2:6]
        i0 = iou(box, tb)
        if i0 < 0.2:
            continue
        rb = refine(img, box)
        i1 = iou(rb, tb) if rb is not None else i0
        avg = None if rb is None else tuple((a + b) / 2 for a, b in zip(box, rb))
        i2 = iou(avg, tb) if avg is not None else i0
        rows.append((night, tb[3] - tb[1], p[1], i0, i1, i2))
    del d
R = np.array(rows, dtype=float)
print(len(R), "zoom frames with a centre person on a thief")
for lo, hi in ((0, 45), (45, 60), (60, 80), (80, 120), (120, 999)):
    for nt in (0, 1):
        s = R[(R[:, 1] >= lo) & (R[:, 1] < hi) & (R[:, 0] == nt)]
        if len(s) == 0:
            continue
        print(f"{'night' if nt else 'day':5s} truth h {lo}-{hi}: n {len(s):4d} | IoU<0.5: first {np.mean(s[:, 3] < 0.5):.3f}"
              f" refined {np.mean(s[:, 4] < 0.5):.3f} avg {np.mean(s[:, 5] < 0.5):.3f} | mean IoU {s[:, 3].mean():.3f} {s[:, 4].mean():.3f} {s[:, 5].mean():.3f}")
