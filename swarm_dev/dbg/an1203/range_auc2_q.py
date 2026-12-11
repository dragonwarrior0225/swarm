"""Night (or day) same-man pair AUC by the range both looks were taken from: look distance, outfit mismatch and v76's
folded d_eq. Pairs: crops of one seed >= 150 steps apart. python dbg/range_auc.py "GLOB" REID ATTR [day]"""
import glob, json, sys
import numpy as np, onnxruntime as ort
val, reid_path, attr_path = sys.argv[1], sys.argv[2], sys.argv[3]
want_night = not (len(sys.argv) > 4 and sys.argv[4] == "day")
REID_MAP = ((-0.0129, 1.1370), (0.0381, 1.2542))
OUTFIT_MAP = ((-0.7632, 0.3768, 0.0833), (-0.819, 0.5267, 0.092))
SLOTS = (35, 12, 16, 9, 4, 6, 2, 2, 2); OFF = np.cumsum((0,) + SLOTS)
X, meta = [], []
for f in sorted({f for p in val.split(",") for f in glob.glob(p)}):
    d = np.load(f); m = json.loads(str(d["meta"]))
    keep = [i for i, q in enumerate(m) if bool(q["night"]) == want_night]
    if keep:
        X.append(d["crops"][keep]); meta.extend(m[i] for i in keep)
X = np.concatenate(X); xs = X.astype(np.float32).transpose(0, 3, 1, 2) / 255.0
def run(path):
    so = ort.SessionOptions(); so.intra_op_num_threads = 16
    s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"]); n = s.get_inputs()[0].name
    return np.concatenate([s.run(None, {n: xs[i:i + 1]})[0] for i in range(len(xs))])
E = run(reid_path); P = np.exp(run(attr_path))
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta])
step = np.array([m["step"] for m in meta]); rng = np.array([m["range"] for m in meta])
iu = np.triu_indices(len(X), 1)
ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 150)
a, b = iu[0][ok], iu[1][ok]; y = man[a] == man[b]
k = 1 if want_night else 0
d = REID_MAP[k][0] + REID_MAP[k][1] * np.sum((E[a] - E[b]) ** 2, axis=1)
mis = np.zeros(len(a))
for j in range(len(SLOTS)):
    mis -= np.log(np.sum(P[a, OFF[j]:OFF[j + 1]] * P[b, OFF[j]:OFF[j + 1]], axis=1) + 1e-4)
deq = OUTFIT_MAP[k][0] + OUTFIT_MAP[k][1] * d + OUTFIT_MAP[k][2] * mis
def auc(s, yy):
    if yy.all() or not yy.any(): return float("nan")
    r = s.argsort().argsort(); return 1.0 - (r[yy].sum() - yy.sum() * (yy.sum() - 1) / 2) / (yy.sum() * (~yy).sum())
print(f"{'night' if want_night else 'day'}: {len(X)} crops, {len(a)} pairs")
bands = ((0, 25), (25, 35), (35, 50), (50, 200))
for i, (l1, h1) in enumerate(bands):
    for l2, h2 in bands[i:]:
        s = (((rng[a] >= l1) & (rng[a] < h1) & (rng[b] >= l2) & (rng[b] < h2)) |
             ((rng[b] >= l1) & (rng[b] < h1) & (rng[a] >= l2) & (rng[a] < h2)))
        if s.sum() >= 30 and y[s].sum() >= 5:
            q = lambda v: " ".join(f"{x:.2f}" for x in np.percentile(v, [10, 50, 90]))
            print(f"  ranges {l1}-{h1} x {l2}-{h2}: pairs {s.sum():5d} same {y[s].sum():4d} | AUC d_eq {auc(deq[s], y[s]):.3f} | d_eq same p10/50/90 {q(deq[s & y])} | mates {q(deq[s & ~y])} | same>0.8 {np.mean(deq[s & y] > 0.8):.3f} mates<0.5 {np.mean(deq[s & ~y] < 0.5):.3f}")
