"""Can night-vision close-ups from the SAME range tell crew mates apart?  Rendered 7x close-ups (data/genz, genz_val),
night seeds, truth boxes; the shipped re-ID net; pairs of the same man in two frames against pairs of two men of one crew,
by the ranges the two close-ups were taken from.   miner_env python dbg/an1207/nir_same_range.py"""
import glob, gzip, pickle, sys, itertools, collections
import numpy as np, cv2, onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession("/root/swarm_dev/pkg/v215/model_reid.onnx", so, providers=["CPUExecutionProvider"])

def embed(img, box):
    h, w = img.shape[:2]
    l, t, r, b = max(0, int(box[0])), max(0, int(box[1])), min(w, int(box[2])), min(h, int(box[3]))
    if r - l < 6 or b - t < 12:
        return None
    small = cv2.resize(np.ascontiguousarray(img[t:b, l:r]), (64, 128), interpolation=cv2.INTER_AREA)
    e = sess.run(None, {"x": np.ascontiguousarray(small.astype(np.float32).transpose(2, 0, 1)[None] / 255.0)})[0][0]
    return e / max(1e-9, np.linalg.norm(e))

files = sorted(glob.glob("/root/swarm_dev/data/genz/*.pkl.gz") + glob.glob("/root/swarm_dev/data/genz_val/*.pkl.gz"))
BANDS = (("near 12-40 m", 12, 40), ("mid 40-55 m", 40, 55), ("far 55-75 m", 55, 75), ("very far 75-90 m", 75, 91))
band = lambda r: next((i for i, (_n, a, b) in enumerate(BANDS) if a <= r < b), None)
same = collections.defaultdict(list); diff = collections.defaultdict(list); crews = 0
for f in files:
    d = pickle.load(gzip.open(f, "rb"))
    if not d["result"]["night"]:
        continue
    per = collections.defaultdict(list)          # thief -> [(band, emb, px)]
    for x in d["frames"]:
        if x["image"] != "zoom":
            continue
        for (k, i, l, t, r, b, ins) in x["labels"]:
            if k != "thief":
                continue
            # only a man the close-up was aimed at: near the middle of the frame, where the night light falls
            if abs((l + r) / 2 - 320) > 90 or abs((t + b) / 2 - 240) > 90:
                continue
            bd = band(x["range"])
            e = embed(x["img"], (l, t, r, b))
            if e is not None and bd is not None:
                per[i].append((bd, e, b - t))
    if len(per) < 2:
        continue
    crews += 1
    for i, v in per.items():
        for (b1, e1, _p1), (b2, e2, _p2) in itertools.combinations(v, 2):
            same[tuple(sorted((b1, b2)))].append(1.0 - float(e1 @ e2))
    for i, j in itertools.combinations(sorted(per), 2):
        for (b1, e1, _p1) in per[i]:
            for (b2, e2, _p2) in per[j]:
                diff[tuple(sorted((b1, b2)))].append(1.0 - float(e1 @ e2))
print(f"night crews of 2+ men: {crews}")
def auc(s, d):
    s, d = np.asarray(s), np.asarray(d)
    allv = np.concatenate([s, d]); order = np.argsort(allv); ranks = np.empty(len(allv)); ranks[order] = np.arange(1, len(allv) + 1)
    return (ranks[len(s):].sum() - len(d) * (len(d) + 1) / 2) / (len(s) * len(d))
print("ranges of the two close-ups        same-man pairs  crew-mate pairs   AUC    error at the best cut   (median distance same / mates)")
for key in sorted(set(same) | set(diff)):
    s, dd = same.get(key, []), diff.get(key, [])
    if len(s) < 20 or len(dd) < 20:
        continue
    cuts = np.quantile(np.concatenate([s, dd]), np.linspace(0.02, 0.98, 97))
    err = min(0.5 * (np.mean(np.asarray(s) > c) + np.mean(np.asarray(dd) <= c)) for c in cuts)
    print(f"  {BANDS[key[0]][0]:17s} x {BANDS[key[1]][0]:17s} {len(s):8d} {len(dd):12d}     {auc(s, dd):.3f}      {100 * err:5.1f} %              {np.median(s):.3f} / {np.median(dd):.3f}")
