"""Same-man vs crew-mate AUC for single looks vs prototypes of k looks (v76 nets, held-out crops, development only).
A prototype = mean embedding / mean garment probabilities of k looks of one man taken within WIN steps; compared with
another prototype of the same seed >= 150 steps away. d_eq with v76's REID_MAP and OUTFIT_MAP.
  python dbg/proto_auc.py "GLOB" REID ATTR"""
import glob, json, sys, random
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
def auc(s, y):
    r = s.argsort().argsort(); return 1.0 - (r[y].sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())
rng = random.Random(0)
for k, win in [tuple(int(v) for v in q.split(":")) for q in (sys.argv[4] if len(sys.argv) > 4 else "1:0,2:600,3:900,4:1500").split(",")]:
    # build prototypes: for each man, consecutive groups of k looks within win steps
    G = []
    by = {}
    for i in np.argsort(step):
        by.setdefault((seed[i], man[i]), []).append(i)
    for key, idx in by.items():
        j = 0
        while j + k <= len(idx):
            grp = idx[j:j + k]
            if step[grp[-1]] - step[grp[0]] <= max(win, 0):
                G.append((key, grp)); j += k
            else:
                j += 1
    ge = np.array([E[g].mean(0) / np.linalg.norm(E[g].mean(0)) for _, g in G]); gp = np.array([P[g].mean(0) for _, g in G])
    gs = np.array([q[0] for q, _ in G]); gm = np.array([q[1] for q, _ in G]); gt0 = np.array([step[g[0]] for _, g in G])
    gt1 = np.array([step[g[-1]] for _, g in G]); gn = np.array([night[g[0]] for _, g in G])
    iu = np.triu_indices(len(G), 1)
    ok = (gs[iu[0]] == gs[iu[1]]) & ((gt0[iu[1]] - gt1[iu[0]] >= 150) | (gt0[iu[0]] - gt1[iu[1]] >= 150))
    a, b = iu[0][ok], iu[1][ok]; y = gm[a] == gm[b]
    raw = np.sum((ge[a] - ge[b]) ** 2, 1)
    mis = sum(-np.log(np.sum(gp[a, OFF[j]:OFF[j + 1]] * gp[b, OFF[j]:OFF[j + 1]], 1) + 1e-4) for j in range(len(SL)))
    out = []
    for nm, sel, kk in (("day", ~gn[a] & ~gn[b], 0), ("night", gn[a] & gn[b], 1)):
        d = REID_MAP[kk][0] + REID_MAP[kk][1] * raw[sel]; c = OUTFIT_MAP[kk]; deq = c[0] + c[1] * d + c[2] * mis[sel]
        yy = y[sel]
        cut = np.quantile(deq[yy], 0.95) if yy.any() else 0
        out.append(f"{nm} pairs {sel.sum():5d} AUC d_eq {auc(deq, yy):.4f} mates in 95% cut {np.mean(deq[~yy] <= cut):.3f}")
    print(f"k={k}: " + " | ".join(out))
