"""Same-man vs crew-mate on held-out seeds (pair/train_pair.py's val split), single look vs single look:
the agent's current re-ID distance, its re-ID + garment combination (OUTFIT_MAP), the pairwise net, and the pairwise
net + garment mismatch (logistic fit on half the seeds, scored on the other half).
  python pair/eval_pair.py MODEL_ONNX [MAXPAIRS]"""
import sys, glob, json, zlib, random, math
import numpy as np, cv2, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev")
H, W = 128, 64
OUTFIT_SLOTS = (35, 12, 16, 9, 4, 6, 2, 2, 2)
REID_MAP = ((-0.0129, 1.1370), (0.0381, 1.2542))
OUTFIT_MAP = ((-0.7632, 0.3768, 0.0833), (-0.819, 0.5267, 0.092))
maxp = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
X, meta = [], []
for f in sorted({f for p in "crops/hr5/*.npz,crops/tr/*.npz,crops/tr2/*.npz,crops/tr3/*.npz,crops/tr4/*.npz,crops/gen/*.npz".split(",") for f in glob.glob("/root/swarm_dev/" + p)}):
    try:
        d = np.load(f); m = json.loads(str(d["meta"]))
    except Exception:
        continue
    if not len(m) or zlib.crc32(str(m[0]["seed"]).encode()) % 7 != 0: continue
    c = d["crops"]
    if c.shape[1] != H: c = np.stack([cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA) for x in c])
    X.append(c); meta.extend(m)
X = np.concatenate(X)
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta]); night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
ids, by_seed = {}, {}
for i in range(len(X)): ids.setdefault((seed[i], man[i]), []).append(i)
for k in ids: by_seed.setdefault(k[0], []).append(k)
rng = random.Random(1); P = []
for k, v in ids.items():
    mates = [m for m in by_seed[k[0]] if m != k]
    for i in v:
        for j in v:
            if i < j and abs(step[i] - step[j]) >= 30 and rng.random() < 0.3: P.append((i, j, 1))
        for m in mates:
            for j in ids[m]:
                if i < j and rng.random() < 0.3: P.append((i, j, 0))
rng.shuffle(P); P = P[:maxp]
A = np.array([p[0] for p in P]); B = np.array([p[1] for p in P]); Y = np.array([p[2] for p in P]); N = night[A]
used = np.unique(np.concatenate([A, B]))
print(f"val crops {len(X)}, pairs {len(P)} (same {Y.sum()}, night {N.sum()}), crops used {len(used)}", flush=True)
so = ort.SessionOptions(); so.intra_op_num_threads = 4
reid = ort.InferenceSession("/root/swarm_dev/pkg/v98b/model_reid.onnx", so, providers=["CPUExecutionProvider"])
attr = ort.InferenceSession("/root/swarm_dev/pkg/v98b/model_attr.onnx", so, providers=["CPUExecutionProvider"])
pair = ort.InferenceSession(sys.argv[1], so, providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
E, T = {}, {}
for i in used:
    x = (X[i].astype(np.float32).transpose(2, 0, 1)[None] / 255.0)
    e = reid.run(None, {"x": x})[0][0]; E[int(i)] = e / max(1e-6, np.linalg.norm(e))
    T[int(i)] = np.exp(np.asarray(attr.run(None, {"x": x})[0][0], dtype=np.float64))
def mism(pa, pb):
    s, o = 0.0, 0
    for n in OUTFIT_SLOTS:
        s -= math.log(float(np.dot(pa[o:o + n], pb[o:o + n])) + 1e-4); o += n
    return s
raw = np.array([float(np.sum((E[a] - E[b]) ** 2)) for a, b in zip(A, B)])
dlook = np.where(N, REID_MAP[1][0] + REID_MAP[1][1] * raw, REID_MAP[0][0] + REID_MAP[0][1] * raw)
mis = np.array([mism(T[a], T[b]) for a, b in zip(A, B)])
dcomb = np.where(N, OUTFIT_MAP[1][0] + OUTFIT_MAP[1][1] * dlook + OUTFIT_MAP[1][2] * mis, OUTFIT_MAP[0][0] + OUTFIT_MAP[0][1] * dlook + OUTFIT_MAP[0][2] * mis)
logit = np.zeros(len(P))
for s in range(0, len(P), 256):
    a = X[A[s:s + 256]].astype(np.float32).transpose(0, 3, 1, 2) / 255.0; b = X[B[s:s + 256]].astype(np.float32).transpose(0, 3, 1, 2) / 255.0
    logit[s:s + 256] = np.concatenate([pair.run(None, {"a": a[j:j + 1], "b": b[j:j + 1]})[0] for j in range(len(a))])
def auc(score, y):
    order = np.argsort(score); r = np.empty(len(score)); r[order] = np.arange(1, len(score) + 1)
    pos = y == 1; n1, n0 = pos.sum(), (~pos).sum()
    return float((r[pos].sum() - n1 * (n1 + 1) / 2) / max(1, n1 * n0))
half = np.array([zlib.crc32(seed[a].encode()) % 2 == 0 for a in A])
class LogisticRegression:
    def fit(self, Xf, y):
        Z = np.hstack([np.ones((len(Xf), 1)), Xf]); w = np.zeros(Z.shape[1])
        for _ in range(50):
            p = 1 / (1 + np.exp(-Z @ w)); g = Z.T @ (y - p); Hm = (Z * (p * (1 - p))[:, None]).T @ Z + 1e-6 * np.eye(len(w))
            w += np.linalg.solve(Hm, g)
        self.w = w; self.coef_ = w[None, 1:]; return self
    def decision_function(self, Xf):
        return np.hstack([np.ones((len(Xf), 1)), Xf]) @ self.w
for nm, m in (("day", ~N), ("night", N)):
    feat = np.stack([logit, mis], 1)
    lr = LogisticRegression().fit(feat[m & half], Y[m & half])
    comb = lr.decision_function(feat)
    t = m & ~half
    print(f"{nm}: re-ID only {auc(-dlook[t], Y[t]):.4f} | agent re-ID+garments {auc(-dcomb[t], Y[t]):.4f} | pairwise {auc(logit[t], Y[t]):.4f} | pairwise+garments {auc(comb[t], Y[t]):.4f}  (coef {lr.coef_.round(3).tolist()})", flush=True)
    # mates wrongly above the agent's own operating points: share of mates scored more alike than 90% of true pairs
    for name, sc in (("agent", -dcomb), ("pair+garm", comb)):
        thr = np.percentile(sc[t & (Y == 1)], 10)
        print(f"    {name}: mates scored above the 10th pct of true pairs: {np.mean(sc[t & (Y == 0)] > thr):.3f}", flush=True)
np.savez("/root/swarm_dev/models/pair_eval.npz", A=A, B=B, Y=Y, N=N, logit=logit, mis=mis, dlook=dlook, dcomb=dcomb, half=half)
