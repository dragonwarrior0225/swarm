"""Maps for a joint identity net (id80.py: outputs e and logp) onto the scale the agent's same-man rule reads.

REID_MAP: by day and by night, the look distance a + b * raw whose logistic odds of one man match reid_f's at that
distance (as dbg/reid_calib.py). OUTFIT_MAP: d_eq = c0 + c1 * d + c2 * mismatch, the joint fit's odds on that scale
(as dbg/outfit_calib.py). Pairs: crops of one seed at least 150 steps apart. No flip, as the agent runs it.

  python dbg/id_calib.py "VAL_GLOB" ID_ONNX [BASE_REID_ONNX]
"""
import glob, json, sys
import numpy as np, onnxruntime as ort, cv2

val, id_path = sys.argv[1], sys.argv[2]
base_path = sys.argv[3] if len(sys.argv) > 3 else "/root/swarm_dev/models/reid_f/reid.onnx"
SLOTS = (35, 12, 16, 9, 4, 6, 2, 2, 2); OFF = np.cumsum((0,) + SLOTS)
X, meta = [], []
for f in sorted({f for p in val.split(",") for f in glob.glob(p)}):
    d = np.load(f); m = json.loads(str(d["meta"]))
    if m:
        X.append(d["crops"]); meta.extend(m)
X = np.concatenate(X)


def outputs(path):
    so = ort.SessionOptions(); so.intra_op_num_threads = 16
    s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    shp = s.get_inputs()[0].shape; H, W = int(shp[2]), int(shp[3])
    res = []
    for x in X:
        if x.shape[0] != H:
            x = cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA if x.shape[0] > H else cv2.INTER_LINEAR)
        res.append(s.run(None, {"x": x.astype(np.float32).transpose(2, 0, 1)[None] / 255.0}))
    return [np.concatenate([r[k] for r in res]) for k in range(len(res[0]))]


Eb = outputs(base_path)[0]
E, L = outputs(id_path)
P = np.exp(L)
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta])
night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
iu = np.triu_indices(len(X), 1)
ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 150)
a, b = iu[0][ok], iu[1][ok]
same = man[a] == man[b]
raw_b = np.sum((Eb[a] - Eb[b]) ** 2, 1)
raw = np.sum((E[a] - E[b]) ** 2, 1)
mis = sum(-np.log(np.sum(P[a, OFF[j]:OFF[j + 1]] * P[b, OFF[j]:OFF[j + 1]], 1) + 1e-4) for j in range(len(SLOTS)))


def fit(Fs, y):
    Fm = np.column_stack([np.ones(len(y))] + Fs); w = np.zeros(Fm.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-np.clip(Fm @ w, -30, 30))); g = Fm.T @ (p - y) + 1e-3 * w
        Hs = (Fm * (p * (1 - p))[:, None]).T @ Fm + 1e-3 * np.eye(len(w)); w -= np.linalg.solve(Hs, g)
    return w


def auc(s, y):
    r = s.argsort().argsort(); return 1.0 - (r[y].sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())


rmap, omap = [], []
for name, sel in (("day", ~night[a] & ~night[b]), ("night", night[a] & night[b])):
    y = same[sel]
    af, bf = fit([raw_b[sel]], y.astype(float))
    ag, bg = fit([raw[sel]], y.astype(float))
    m0, m1 = (ag - af) / bf, bg / bf
    d = m0 + m1 * raw[sel]
    al, be = fit([d], y.astype(float)); c = fit([d, mis[sel]], y.astype(float))
    joint = c[0] + c[1] * d + c[2] * mis[sel]
    rmap.append((round(float(m0), 4), round(float(m1), 4)))
    omap.append((round(float((c[0] - al) / be), 4), round(float(c[1] / be), 4), round(float(c[2] / be), 4)))
    print(f"{name}: pairs {sel.sum()} | AUC base look {auc(raw_b[sel], y):.4f} | new look {auc(raw[sel], y):.4f} outfit "
          f"{auc(mis[sel], y):.4f} joint {auc(-joint, y):.4f}")
print("REID_MAP =", tuple(rmap), "  # (day, night): reid_f-scale distance = a + b * raw")
print("OUTFIT_MAP =", tuple(omap), "  # (day, night): d_eq = c0 + c1 * d + c2 * mismatch")
