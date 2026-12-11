"""Query of q looks (within QW steps) vs a man's prototype of k looks (any time, >= 150 steps from the query): d_eq AUC
and mates inside the 95%-same cut (v76 nets, held-out crops). python dbg/proto_q.py "GLOB" REID ATTR"""
import glob, json, sys, itertools
import numpy as np, onnxruntime as ort
REID_MAP = ((-0.0129, 1.1370), (0.0381, 1.2542)); OUTFIT_MAP = ((-0.6857, 0.4488, 0.0766), (-0.7524, 0.5879, 0.0843))
SL = (35, 12, 16, 9, 4, 6, 2, 2, 2); OFF = np.cumsum((0,) + SL)
X, meta = [], []
for f in sorted(glob.glob(sys.argv[1])):
    d = np.load(f); m = json.loads(str(d["meta"]))
    if m: X.append(d["crops"]); meta.extend(m)
X = np.concatenate(X); xs = X.astype(np.float32).transpose(0, 3, 1, 2) / 255.0
def run(p):
    so = ort.SessionOptions(); so.intra_op_num_threads = 16
    s = ort.InferenceSession(p, so, providers=["CPUExecutionProvider"]); n = s.get_inputs()[0].name
    return np.concatenate([s.run(None, {n: xs[i:i + 1]})[0] for i in range(len(xs))])
E = run(sys.argv[2]); P = np.exp(run(sys.argv[3]))
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta])
night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
by = {}
for i in np.argsort(step):
    by.setdefault((seed[i], man[i]), []).append(int(i))
def auc(s, y):
    r = s.argsort().argsort(); return 1.0 - (r[y].sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())
rng = np.random.default_rng(0)
for q, k in ((1, 1), (1, 3), (1, 5), (2, 3), (2, 5), (3, 5)):
    rows = []
    for key, idx in by.items():
        # queries: q consecutive looks within 300 steps
        for j in range(0, len(idx) - q + 1, max(1, q)):
            Q = idx[j:j + q]
            if step[Q[-1]] - step[Q[0]] > 300:
                continue
            for key2, idx2 in by.items():
                if key2[0] != key[0]:
                    continue
                far = [i for i in idx2 if abs(step[i] - step[Q[0]]) >= 150 and abs(step[i] - step[Q[-1]]) >= 150 and i not in Q]
                if len(far) < k:
                    continue
                Kset = list(rng.choice(far, k, replace=False))
                rows.append((Q, Kset, key == key2, night[Q[0]]))
    out = []
    for nm, nt, kk in (("day", False, 0), ("night", True, 1)):
        R = [r for r in rows if r[3] == nt]
        if not R:
            continue
        y = np.array([r[2] for r in R])
        eq = np.array([E[r[0]].mean(0) for r in R]); eq /= np.linalg.norm(eq, axis=1, keepdims=True)
        ek = np.array([E[r[1]].mean(0) for r in R]); ek /= np.linalg.norm(ek, axis=1, keepdims=True)
        pq = np.array([P[r[0]].mean(0) for r in R]); pk = np.array([P[r[1]].mean(0) for r in R])
        d = REID_MAP[kk][0] + REID_MAP[kk][1] * np.sum((eq - ek) ** 2, 1)
        mis = sum(-np.log(np.sum(pq[:, OFF[j]:OFF[j + 1]] * pk[:, OFF[j]:OFF[j + 1]], 1) + 1e-4) for j in range(len(SL)))
        c = OUTFIT_MAP[kk]; deq = c[0] + c[1] * d + c[2] * mis
        cut = np.quantile(deq[y], 0.95)
        out.append(f"{nm} n {len(R):5d} AUC {auc(deq, y):.4f} mates in cut {np.mean(deq[~y] <= cut):.3f}")
    print(f"query {q} looks vs prototype {k}: " + " | ".join(out))
