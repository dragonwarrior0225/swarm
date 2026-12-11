"""Night close-ups: for centred thieves and centred dogs, what the zoom net calls the centre (person >= thr, dog >= 0.4
with no person, nothing).  python dbg/zoom_dog_eval.py MODEL_ONNX [night|day]"""
import sys, glob, gzip, pickle, math, collections
import numpy as np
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
import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"])
when = sys.argv[2] if len(sys.argv) > 2 else "night"
C = collections.Counter()
for f in sorted(glob.glob("data/c62_val/*.pkl.gz") + glob.glob("data/genz_val/*.pkl.gz")):
    d = pickle.load(gzip.open(f))
    for x in d["frames"]:
        if x.get("image") != "zoom" or bool(x.get("night")) != (when == "night"):
            continue
        img = x["img"]
        if img.dtype == np.uint8:
            img = img.astype(np.float32) / 255.0
        H, W = img.shape[:2]
        cen = [l for l in x["labels"] if math.hypot((l[2] + l[4]) / 2 - W / 2, (l[3] + l[5]) / 2 - H / 2) < 0.25 * W and (l[5] - l[3]) >= 8]
        kinds = {l[0] for l in cen}
        if "thief" in kinds:
            kind = "thief"
        elif "dog" in kinds:
            kind = "dog"
        else:
            continue
        out = sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0]
        dets = [q for q in decode(out) if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
        p = max((q[1] for q in dets if q[0] == 0), default=0.0)
        dog = max((q[1] for q in dets if q[0] == 1), default=0.0)
        call = "person" if p >= 0.6 else "dog>=.6" if dog >= 0.6 else "dog.4-.6" if dog >= 0.4 else "weak person" if p >= 0.4 else "nothing"
        C[(kind, call)] += 1
for k in sorted(C):
    print(k, C[k])
