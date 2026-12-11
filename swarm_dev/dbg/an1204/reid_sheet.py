"""Contact sheet of crew-mate pairs the shipped look model confuses although their tops have the same colour and their
bottoms differ (real day close-ups, crops/hr5).  Each column: man A (2 crops) | man B (2 crops)."""
import sys, glob, json, ast, collections, random
import numpy as np, cv2
import onnxruntime as ort
NIGHT = int(sys.argv[2]) if len(sys.argv) > 2 else 0
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession("/root/swarm_dev/v100/model_reid.onnx", so, providers=["CPUExecutionProvider"])
X, M = [], []
for f in sorted(glob.glob("/root/swarm_dev/crops/hr5/*.npz"))[:500]:
    try:
        z = np.load(f); m = json.loads(str(z["meta"]))
    except Exception:
        continue
    if len(m):
        X.append(z["crops"]); M.extend(m)
X = np.concatenate(X)
for m in M:
    m["attrs"] = ast.literal_eval(m["attrs"]) if isinstance(m["attrs"], str) else m["attrs"]
small = np.stack([cv2.resize(x, (64, 128), interpolation=cv2.INTER_AREA) for x in X])
E = np.concatenate([sess.run(None, {"x": np.ascontiguousarray(small[i:i + 1].astype(np.float32).transpose(0, 3, 1, 2) / 255.0)})[0] for i in range(len(small))])
E /= np.maximum(1e-9, np.linalg.norm(E, axis=1, keepdims=True))
by = collections.defaultdict(list)
for i, m in enumerate(M):
    if bool(m["night"]) == bool(NIGHT):
        by[m["seed"]].append(i)
pairs = []
for seed, ix in by.items():
    for a in ix:
        for b in ix:
            ma, mb = M[a], M[b]
            if ma["man"] >= mb["man"]:
                continue
            cd = float(np.linalg.norm(np.array(ma["attrs"]["top_rgb"]) - np.array(mb["attrs"]["top_rgb"])))
            if cd >= 0.08 or (ma["attrs"]["bottom"], ma["attrs"]["bottom_c"]) == (mb["attrs"]["bottom"], mb["attrs"]["bottom_c"]):
                continue
            d = float(2 - 2 * E[a] @ E[b])
            pairs.append((d, a, b))
pairs.sort()
print(len(pairs), "same-top-colour, different-bottom mate crop pairs; d quantiles", np.round(np.quantile([p[0] for p in pairs], [.05, .25, .5]), 2))
seen, pick = set(), []
for d, a, b in pairs:                       # the most confused pair of crops for each pair of men
    key = (M[a]["seed"], M[a]["man"], M[b]["man"])
    if key in seen:
        continue
    seen.add(key); pick.append((d, a, b))
    if len(pick) >= 14:
        break
tiles = []
for d, a, b in pick:
    col = np.concatenate([X[a], X[b]], axis=1)[:, :, ::-1].copy()
    cv2.putText(col, f"{d:.2f}", (2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    aa, bb = M[a]["attrs"], M[b]["attrs"]
    cv2.putText(col, f"{aa['top'][:6]} {aa['bottom'][:5]}{aa['bottom_c']} {aa['back'][:4]}", (2, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
    cv2.putText(col, f"{bb['top'][:6]} {bb['bottom'][:5]}{bb['bottom_c']} {bb['back'][:4]}", (130, 252), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
    tiles.append(col)
sheet = np.concatenate([np.concatenate(tiles[:7], axis=1), np.concatenate(tiles[7:14], axis=1)], axis=0)
cv2.imwrite(sys.argv[1], sheet)
for d, a, b in pick:
    print(round(d, 2), M[a]["attrs"]["top"], M[a]["attrs"]["top_rgb"], M[a]["attrs"]["bottom"], M[a]["attrs"]["bottom_c"], M[a]["attrs"]["back"], M[a]["attrs"]["head"], "| px", M[a].get("px"), M[a]["stage"],
          "||", M[b]["attrs"]["top"], M[b]["attrs"]["bottom"], M[b]["attrs"]["bottom_c"], M[b]["attrs"]["back"], M[b]["attrs"]["head"], "| px", M[b].get("px"), M[b]["stage"])
