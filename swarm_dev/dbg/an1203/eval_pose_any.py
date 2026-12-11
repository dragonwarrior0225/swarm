"""Wide detector recall on recorded frames by the shape of the man's box (upright, squat, lying flat).
  python dbg/eval_pose.py MODEL_ONNX "GLOB" FEED [night|day] [MAX_FILES]"""
import glob, gzip, pickle, sys, random
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
from det import decode
model, pattern, feed = sys.argv[1], sys.argv[2], sys.argv[3]
import os
ANY_IN = os.environ.get("ANY_IN", "0") == "1"
when = sys.argv[4] if len(sys.argv) > 4 else "all"
cap = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 9
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)}); random.Random(3).shuffle(files); files = files[:cap]
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
SH = ("upright (h > 1.5 w)", "squat", "flat (w > 1.3 h)")
SZ = ((10, 25), (25, 50), (50, 999))
THR = (0.35, 0.5, 0.6)
tot = {}; hit = {}; asdog = {}
frames = 0
for f in files:
    try: d = pickle.load(gzip.open(f, "rb"))
    except Exception: continue
    if when != "all" and d["result"]["night"] != (when == "night"): continue
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != feed: continue
        frames += 1
        img = np.asarray(x["img"], dtype=np.float32) / 255.0
        if img.ndim == 2: img = img[:, :, None]
        dets = decode(sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0])
        for l in x["labels"]:
            if l[0] != "thief" or not (l[6] or ANY_IN): continue
            w, h = l[4] - l[2], l[5] - l[3]
            big = max(w, h)
            sz = next((s for s in SZ if s[0] <= big < s[1]), None)
            if sz is None: continue
            sh = SH[0] if h > 1.5 * w else (SH[2] if w > 1.3 * h else SH[1])
            k = (sh, sz); tot[k] = tot.get(k, 0) + 1
            best = max((q[1] for q in dets if q[0] == 0 and iou(q[2:6], l[2:6]) >= 0.3), default=0.0)
            dog = max((q[1] for q in dets if q[0] == 1 and iou(q[2:6], l[2:6]) >= 0.3), default=0.0)
            for t in THR:
                hit[(k, t)] = hit.get((k, t), 0) + int(best >= t)
            asdog[k] = asdog.get(k, 0) + int(dog >= 0.45 and best < 0.35)
print(model, feed, when, "frames", frames)
for sh in SH:
    for sz in SZ:
        k = (sh, sz); n = tot.get(k, 0)
        if n: print(f"  {sh:20s} longest side {sz[0]:3d}-{sz[1]:3d} px: n {n:5d}  found " + "  ".join(f">={t}: {100 * hit.get((k, t), 0) / n:5.1f}%" for t in THR) + f"   taken for a dog: {100 * asdog.get(k, 0) / n:4.1f}%")
