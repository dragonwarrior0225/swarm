"""Compare look networks on the agent's own close-ups and map a new one's distances onto reid_f's scale (development).

Pairs: crops of one seed at least 15 s apart (same man vs crew mate), by day and by night, also split by pose (box wider
than 1/1.1 of its height = lying flat). For each network: AUC, and a logistic P(same | distance); the map a + b * raw
makes the new network's distance mean the same odds as reid_f's at that distance, which is what the agent's same-man
rule was fitted on.

  python dbg/reid_calib.py "VAL_GLOB" MODEL_ONNX [MODEL_ONNX ...]
"""
import glob, json, sys
import numpy as np, onnxruntime as ort

val, models = sys.argv[1], sys.argv[2:]
X, meta = [], []
for f in sorted({f for p in val.split(",") for f in glob.glob(p)}):
    try:
        d = np.load(f); m = json.loads(str(d["meta"]))
    except Exception:  # noqa: BLE001
        continue
    if len(m):
        X.append(d["crops"]); meta.extend(m)
X = np.concatenate(X)
seed = np.array([str(m["seed"]) for m in meta]); man = np.array([m["man"] for m in meta])
night = np.array([bool(m["night"]) for m in meta]); step = np.array([m["step"] for m in meta])
box = np.array([m["box"] for m in meta], dtype=float)
flat = (box[:, 2] - box[:, 0]) * 1.1 > (box[:, 3] - box[:, 1])
iu = np.triu_indices(len(X), 1)
ok = (seed[iu[0]] == seed[iu[1]]) & (np.abs(step[iu[0]] - step[iu[1]]) >= 150)
a_i, b_i = iu[0][ok], iu[1][ok]
same = man[a_i] == man[b_i]
nt = night[a_i] & night[b_i]; dy = ~night[a_i] & ~night[b_i]
mixed = flat[a_i] != flat[b_i]
print(f"{len(X)} crops, {len(a_i)} pairs ({same.sum()} same)")


def embed(path):
    so = ort.SessionOptions(); so.intra_op_num_threads = 8
    s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    xs = X.astype(np.float32).transpose(0, 3, 1, 2) / 255.0
    return np.concatenate([s.run(None, {"x": xs[i:i + 1]})[0] for i in range(len(xs))])


def auc(d, y):
    if y.all() or not y.any():
        return float("nan")
    r = d.argsort().argsort()
    pos = r[y]
    return 1.0 - (pos.sum() - y.sum() * (y.sum() - 1) / 2) / (y.sum() * (~y).sum())


def logit_fit(d, y):
    w = np.zeros(2); F = np.column_stack([np.ones(len(d)), d])
    for _ in range(50):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - y) + 1e-3 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + 1e-3 * np.eye(2); w -= np.linalg.solve(H, g)
    return w


fits = {}
for path in models:
    E = embed(path)
    D = np.sum((E[a_i] - E[b_i]) ** 2, axis=1)
    line = f"{path}:"
    for name, sel in (("day", dy), ("night", nt)):
        line += f" {name} AUC {auc(D[sel], same[sel]):.4f} (upright {auc(D[sel & ~mixed], same[sel & ~mixed]):.4f}, mixed pose {auc(D[sel & mixed], same[sel & mixed]):.4f})"
        fits[(path, name)] = logit_fit(D[sel], same[sel].astype(float))
    print(line)
base = models[0]
for path in models[1:]:
    out = []
    for name in ("day", "night"):
        af, bf = fits[(base, name)]; ag, bg = fits[(path, name)]
        out.append((round(float((ag - af) / bf), 4), round(float(bg / bf), 4)))
    print(f"REID_MAP for {path} onto {base}: {tuple(out)}   # (day, night): a + b * raw")
