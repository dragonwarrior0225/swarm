"""Squared-distance thresholds for the look network on held-out close-ups: same man vs crew mate, by day and night,
with crops boxed by the zoom network itself (as the agent boxes them), so the numbers hold for the agent."""
import glob, gzip, math, pickle, sys
import numpy as np, onnxruntime as ort, cv2
sys.path.insert(0, "/root/swarm_dev")
from det import decode, iou
so = ort.SessionOptions(); so.intra_op_num_threads = 4
reid = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"])
zoom = ort.InferenceSession(sys.argv[2], so, providers=["CPUExecutionProvider"])
items = []
for f in sorted({x for p in sys.argv[3].split(",") for x in glob.glob(p)}):
    with gzip.open(f, "rb") as fh:
        d = pickle.load(fh)
    seed = d["result"]["seed"]
    for fr in d["frames"]:
        if fr["image"] != "zoom":
            continue
        img = fr["img"].astype(np.float32) / 255.0
        H, W = img.shape[:2]
        dets = [q for q in decode(zoom.run(None, {"x": img.transpose(2, 0, 1)[None]})[0][0], thresh=0.45) if q[0] == 0
                and math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
        if not dets:
            continue
        q = max(dets, key=lambda q: q[1])
        labs = [l for l in fr["labels"] if l[0] == "thief"]
        best = max(((iou(q[2:], l[2:6]), l) for l in labs), default=(0, None), key=lambda z: z[0])
        if best[1] is None or best[0] < 0.5:
            continue
        l, t, r, b = max(0, int(q[2])), max(0, int(q[3])), min(W, int(q[4])), min(H, int(q[5]))
        if r - l < 6 or b - t < 12:
            continue
        c = cv2.resize(fr["img"][t:b, l:r], (48, 96), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        e = reid.run(None, {"x": c.transpose(2, 0, 1)[None]})[0][0]
        items.append((seed, best[1][1], bool(fr["night"]), int(fr["step"]), e))
print(len(items), "close-ups boxed by the zoom net on a thief")
for night in (False, True):
    same, diff = [], []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a[0] != b[0] or a[2] != night or abs(a[3] - b[3]) < 120:
                continue
            dd = float(np.sum((a[4] - b[4]) ** 2))
            (same if a[1] == b[1] else diff).append(dd)
    s, df = np.array(same), np.array(diff)
    print("NIGHT" if night else "DAY", f"same pairs {len(s)}, crew-mate pairs {len(df)}")
    if not len(s) or not len(df):
        continue
    for q in (0.95, 0.97, 0.99):
        t = np.quantile(s, q)
        print(f"   DIFF at same-man q{int(q*100)} = {t:.3f}: crew mates above it {np.mean(df > t):.1%}")
    for q in (0.01, 0.02, 0.05):
        t = np.quantile(df, q)
        print(f"   SAME at crew-mate q{int(q*100):02d} = {t:.3f}: same-man pairs below it {np.mean(s < t):.1%}")
