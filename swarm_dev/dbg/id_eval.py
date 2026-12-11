"""Same-man pair AUC on held-out close-ups for a look net + garment net pair, or one joint id net (development only).
Flip-averaged; joint = logistic of look distance and outfit mismatch fitted on the pairs. Pairs: same seed >= 150 steps.
  python dbg/id_eval.py "GLOB" REID.onnx ATTR.onnx      or      python dbg/id_eval.py "GLOB" ID.onnx"""
import glob, json, sys
import numpy as np, onnxruntime as ort, cv2
SLOTS = (35, 12, 16, 9, 4, 6, 2, 2, 2); OFF = np.cumsum((0,) + SLOTS)
X, meta = [], []
for f in sorted({f for p in sys.argv[1].split(",") for f in glob.glob(p)}):
    d = np.load(f); m = json.loads(str(d["meta"]))
    if m: X.append(d["crops"]); meta.extend(m)
X = np.concatenate(X)
def sess(p):
    so = ort.SessionOptions(); so.intra_op_num_threads = 16
    return ort.InferenceSession(p, so, providers=["CPUExecutionProvider"])
def run(s, k):
    shp = s.get_inputs()[0].shape; H, W = int(shp[2]), int(shp[3])
    out = []
    for x in X:
        if x.shape[0] != H:
            x = cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA if x.shape[0] > H else cv2.INTER_LINEAR)
        a = x.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
        r1 = s.run(None, {"x": a}); r2 = s.run(None, {"x": np.ascontiguousarray(a[:, :, :, ::-1])})
        out.append((r1[k][0], r2[k][0]))
    return out
if len(sys.argv) > 3:
    r = run(sess(sys.argv[2]), 0); E = np.array([a + b for a, b in r]); E /= np.linalg.norm(E, axis=1, keepdims=True)
    r = run(sess(sys.argv[3]), 0); P = np.array([(np.exp(a) + np.exp(b)) / 2 for a, b in r])
else:
    s = sess(sys.argv[2]); r = run(s, 0); E = np.array([a + b for a, b in r]); E /= np.linalg.norm(E, axis=1, keepdims=True)
    r = run(s, 1); P = np.array([(np.exp(a) + np.exp(b)) / 2 for a, b in r])
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta])
night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
iu = np.triu_indices(len(X), 1); ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 150)
a, b = iu[0][ok], iu[1][ok]; y = man[a] == man[b]
d = np.sum((E[a] - E[b]) ** 2, 1)
mis = sum(-np.log(np.sum(P[a, OFF[j]:OFF[j + 1]] * P[b, OFF[j]:OFF[j + 1]], 1) + 1e-4) for j in range(len(SLOTS)))
def auc(s_, y_):
    r_ = s_.argsort().argsort(); return 1.0 - (r_[y_].sum() - y_.sum() * (y_.sum() - 1) / 2) / (y_.sum() * (~y_).sum())
def fit(Fs, yy):
    Fm = np.column_stack([np.ones(len(yy))] + Fs); w = np.zeros(Fm.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(Fm @ w, -30, 30))); g = Fm.T @ (p - yy) + 1e-3 * w
        Hs = (Fm * (p * (1 - p))[:, None]).T @ Fm + 1e-3 * np.eye(len(w)); w -= np.linalg.solve(Hs, g)
    return w
for name, sel in (("day", ~night[a] & ~night[b]), ("night", night[a] & night[b])):
    yy = y[sel]; w = fit([d[sel], mis[sel]], yy.astype(float)); j = -(w[0] + w[1] * d[sel] + w[2] * mis[sel])
    # mates taken for him at the cut that keeps 95% of same-man pairs
    cut = np.quantile(j[yy], 0.95)
    print(f"{name}: pairs {sel.sum()} | AUC look {auc(d[sel], yy):.4f} outfit {auc(mis[sel], yy):.4f} joint {auc(j, yy):.4f}"
          f" | mates inside the 95%-same cut {np.mean(j[~yy] <= cut):.3f}")
