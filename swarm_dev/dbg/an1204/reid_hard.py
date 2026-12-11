"""How well does a close-up look model separate a man from crew mates whose TOP HAS THE SAME COLOUR?
Real close-ups of the agent (crops/hr5: 256x128 crops with the men's outfits).  For day and night: same man (>= 3 s
apart) vs (a) any mate, (b) mates with top colour within 0.08 (RGB distance), (c) mates with a clearly different top.
  python reid_hard.py MODEL_ONNX [CROPS_GLOB] [H W]"""
import sys, glob, json, ast, collections, zlib
import numpy as np, cv2
import onnxruntime as ort
model = sys.argv[1]
pattern = sys.argv[2] if len(sys.argv) > 2 else "/root/swarm_dev/crops/hr5/*.npz"
H, W = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (128, 64)
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
X, M = [], []
for f in sorted(glob.glob(pattern)):
    try:
        z = np.load(f); m = json.loads(str(z["meta"]))
    except Exception:
        continue
    if not len(m):
        continue
    c = z["crops"]
    if c.shape[1] != H:
        c = np.stack([cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA) for x in c])
    X.append(c); M.extend(m)
X = np.concatenate(X)
for m in M:
    if isinstance(m["attrs"], str):
        m["attrs"] = ast.literal_eval(m["attrs"])
E = []
for i in range(0, len(X), 1):
    E.append(sess.run(None, {"x": np.ascontiguousarray(X[i:i + 1].astype(np.float32).transpose(0, 3, 1, 2) / 255.0)})[0])
E = np.concatenate(E)
E = E / np.maximum(1e-9, np.linalg.norm(E, axis=1, keepdims=True))
print(f"{len(X)} crops, {len({(m['seed'], m['man']) for m in M})} men, {len({m['seed'] for m in M})} seeds; model {model}")


def auc_of(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b):
        return float("nan")
    allv = np.concatenate([a, b]); rk = allv.argsort().argsort()
    return float((rk[len(a):].sum() - len(b) * (len(b) - 1) / 2) / (len(a) * len(b)))


by_seed = collections.defaultdict(list)
for i, m in enumerate(M):
    by_seed[(m["seed"], bool(m["night"]))].append(i)
res = collections.defaultdict(list)
for (seed, night), ix in by_seed.items():
    ix = np.array(ix)
    e = E[ix]; D = 2.0 - 2.0 * (e @ e.T)
    for a in range(len(ix)):
        for b in range(a + 1, len(ix)):
            ma, mb = M[ix[a]], M[ix[b]]
            if ma["man"] == mb["man"]:
                if abs(ma["step"] - mb["step"]) >= 150:
                    res[(night, "same")].append(D[a, b])
                continue
            ta, tb = np.array(ma["attrs"]["top_rgb"]), np.array(mb["attrs"]["top_rgb"])
            cd = float(np.linalg.norm(ta - tb))
            res[(night, "mate")].append(D[a, b])
            res[(night, "mate, top colour same (<0.08)" if cd < 0.08 else "mate, top colour near (0.08-0.2)" if cd < 0.2 else "mate, top colour different")].append(D[a, b])
            if cd < 0.08:
                sb = ma["attrs"]["bottom"] == mb["attrs"]["bottom"] and ma["attrs"]["bottom_c"] == mb["attrs"]["bottom_c"]
                res[(night, "mate, top colour same, bottom differs" if not sb else "mate, top colour same, bottom same")].append(D[a, b])
for night in (False, True):
    s = np.array(res[(night, "same")])
    print("night" if night else "day", f"same-man pairs {len(s)}  d 10/50/90%: " + " ".join(f"{q:.2f}" for q in np.quantile(s, [.1, .5, .9])))
    for k in ("mate", "mate, top colour different", "mate, top colour near (0.08-0.2)", "mate, top colour same (<0.08)", "mate, top colour same, bottom differs", "mate, top colour same, bottom same"):
        o = np.array(res[(night, k)])
        if len(o) < 5:
            continue
        print(f"   {k:40s} n {len(o):6d}  AUC {auc_of(s, o):.3f}  below same-man 90%: {np.mean(o < np.quantile(s, 0.9)):.3f}  below same-man 50%: {np.mean(o < np.median(s)):.3f}"
              f"  d 10/50/90%: " + " ".join(f"{q:.2f}" for q in np.quantile(o, [.1, .5, .9])))
