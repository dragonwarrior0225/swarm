"""How much the garment net adds to the look distance, and the map that folds it in (development only).

Pairs as in dbg/reid_calib.py (crops of one seed at least 15 s apart; same man vs crew mate) on held-out close-ups.
d = the agent's look distance (model_reid.onnx mapped by REID_MAP onto reid_f's scale); M = outfit mismatch, minus
the sum over garment slots of log(sum_v p1(v) p2(v)). Fits P(same | d) = s(alpha + beta d) and
P(same | d, M) = s(a0 + a1 d + a2 M) by day and by night; the equivalent distance
d_eq = (a0 - alpha + a1 d + a2 M) / beta has the joint model's odds on the scale the agent's same-man rule reads.
Also prints AUCs for single looks and for 3-look prototypes (mean of looks of one man within 6 s of each other).

  python dbg/outfit_calib.py "VAL_GLOB" REID_ONNX ATTR_ONNX
"""
import glob, json, sys
import numpy as np, onnxruntime as ort

val, reid_path, attr_path = sys.argv[1], sys.argv[2], sys.argv[3]
REID_MAP = ((-0.0129, 1.1370), (0.0381, 1.2542))
import os
if os.environ.get('OC_RMAP'):
    _v = [float(q) for q in os.environ['OC_RMAP'].split(',')]; REID_MAP = ((_v[0], _v[1]), (_v[2], _v[3]))
SLOTS = {"top": 35, "bottom": 12, "head": 16, "back": 9, "mask": 4, "build": 6, "shoes": 2, "gloves": 2, "cutters": 2}
OFF = np.cumsum([0] + list(SLOTS.values()))
X, meta = [], []
for f in sorted({f for p in val.split(",") for f in glob.glob(p)}):
    try:
        d = np.load(f); m = json.loads(str(d["meta"]))
    except Exception:  # noqa: BLE001
        continue
    if len(m):
        X.append(d["crops"]); meta.extend(m)
X = np.concatenate(X)
xs = X.astype(np.float32).transpose(0, 3, 1, 2) / 255.0


def run(path):
    so = ort.SessionOptions(); so.intra_op_num_threads = 8
    s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    name = s.get_inputs()[0].name
    return np.concatenate([s.run(None, {name: xs[i:i + 1]})[0] for i in range(len(xs))])


E = run(reid_path); L = run(attr_path)
import os
if os.environ.get("FLIP"):
    xs = xs[:, :, :, ::-1].copy(); L = np.log((np.exp(L) + np.exp(run(attr_path))) / 2); xs = xs[:, :, :, ::-1].copy()
Pr = np.exp(L)
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta])
night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
iu = np.triu_indices(len(X), 1)
ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 150)
a_i, b_i = iu[0][ok], iu[1][ok]
same = man[a_i] == man[b_i]


def mismatch(pa, pb):
    s = np.zeros(len(pa))
    for j in range(len(SLOTS)):
        s -= np.log(np.sum(pa[:, OFF[j]:OFF[j + 1]] * pb[:, OFF[j]:OFF[j + 1]], axis=1) + 1e-4)
    return s


def auc(d, y):
    if y.all() or not y.any():
        return float("nan")
    r = d.argsort().argsort()
    return 1.0 - (r[y].sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())


def fit(F, y):
    F = np.column_stack([np.ones(len(y))] + F); w = np.zeros(F.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - y) + 1e-3 * w
        Hs = (F * (p * (1 - p))[:, None]).T @ F + 1e-3 * np.eye(len(w)); w -= np.linalg.solve(Hs, g)
    return w


raw = np.sum((E[a_i] - E[b_i]) ** 2, axis=1)
M = mismatch(Pr[a_i], Pr[b_i])
out = {}
for k, (name, sel) in enumerate((("day", ~night[a_i] & ~night[b_i]), ("night", night[a_i] & night[b_i]))):
    d = REID_MAP[k][0] + REID_MAP[k][1] * raw[sel]; m = M[sel]; y = same[sel]
    al, be = fit([d], y.astype(float)); a0, a1, a2 = fit([d, m], y.astype(float))
    joint = a0 + a1 * d + a2 * m
    deq = (a0 - al + a1 * d + a2 * m) / be
    # error rates at the rule's own cut (P = 0.5 under the d-only model) for d and for d_eq
    cut = -al / be
    e_d = (np.mean(d[y] > cut), np.mean(d[~y] < cut)); e_q = (np.mean(deq[y] > cut), np.mean(deq[~y] < cut))
    print(f"{name}: pairs {sel.sum()} same {y.sum()} | AUC look {auc(d, y):.4f} outfit {auc(m, y):.4f} joint {auc(-joint, y):.4f}"
          f" | at P=0.5: look misses same {e_d[0]:.3f} takes mate {e_d[1]:.3f}; joint {e_q[0]:.3f} / {e_q[1]:.3f}")
    out[name] = (round(float((a0 - al) / be), 4), round(float(a1 / be), 4), round(float(a2 / be), 4))
print("OUTFIT_MAP (day, night): d_eq = c0 + c1 * d + c2 * M ->", (out["day"], out["night"]))
# prototypes: mean of up to 3 looks of one man taken within 6 s, vs another such group >= 15 s away
groups = {}
for i in np.argsort(step):
    key = (seed[i], man[i])
    g = groups.setdefault(key, [])
    if g and step[i] - step[g[-1][-1]] <= 60 and len(g[-1]) < 3:
        g[-1].append(i)
    else:
        g.append([i])
G = [(k, grp) for k, gl in groups.items() for grp in gl]
ge = np.array([E[grp].mean(0) / np.linalg.norm(E[grp].mean(0)) for _, grp in G])
gp = np.array([Pr[grp].mean(0) for _, grp in G])
gs = np.array([k[0] for k, _ in G]); gm = np.array([k[1] for k, _ in G]); gt = np.array([step[grp[0]] for _, grp in G])
gn = np.array([night[grp[0]] for _, grp in G])
iu = np.triu_indices(len(G), 1)
ok = (gs[iu[0]] == gs[iu[1]]) & (np.abs(gt[iu[0]] - gt[iu[1]]) >= 150)
pa, pb = iu[0][ok], iu[1][ok]
y = gm[pa] == gm[pb]
r = np.sum((ge[pa] - ge[pb]) ** 2, axis=1); mm = mismatch(gp[pa], gp[pb])
for k, (name, sel) in enumerate((("day", ~gn[pa] & ~gn[pb]), ("night", gn[pa] & gn[pb]))):
    d = REID_MAP[k][0] + REID_MAP[k][1] * r[sel]
    c = out[name]
    print(f"prototypes {name}: pairs {sel.sum()} | AUC look {auc(d, y[sel]):.4f} outfit {auc(mm[sel], y[sel]):.4f}"
          f" d_eq {auc(c[0] + c[1] * d + c[2] * mm[sel], y[sel]):.4f}")
