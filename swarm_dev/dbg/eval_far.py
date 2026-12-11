"""Score a wide detector on recorded/rendered frames by how big the man is in the frame (development only).

  python dbg/eval_far.py MODEL_ONNX "GLOB[,GLOB]" FEED [night|day|all] [MAX_FILES]

Per bucket of the judge's box height: the share of thieves found at a score with a box the judge would accept
(IoU >= 0.5), and the false person detections per 100 frames at each score (on a dog, on nothing).
"""
import glob, gzip, pickle, sys, random
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev")
from det import decode

model, pattern, feed = sys.argv[1], sys.argv[2], sys.argv[3]
when = sys.argv[4] if len(sys.argv) > 4 else "all"
cap = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 9
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
random.Random(3).shuffle(files); files = files[:cap]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


BUCKETS = ((6, 10), (10, 14), (14, 20), (20, 30), (30, 50), (50, 999))
THR = (0.35, 0.5, 0.6, 0.75)
found = {b: {t: 0 for t in THR} for b in BUCKETS}; loose = {b: 0 for b in BUCKETS}; total = {b: 0 for b in BUCKETS}
fp_dog = {t: 0 for t in THR}; fp_none = {t: 0 for t in THR}; fp_out = {t: 0 for t in THR}; frames = 0
for f in files:
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:  # noqa: BLE001
        continue
    if when != "all" and d["result"]["night"] != (when == "night"):
        continue
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != feed:
            continue
        frames += 1
        img = np.asarray(x["img"], dtype=np.float32) / 255.0
        if img.ndim == 2:
            img = img[:, :, None]
        out = sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0]
        dets = [q for q in decode(out) if q[0] == 0]
        thieves = [l for l in x["labels"] if l[0] == "thief"]
        others = [l for l in x["labels"] if l[0] != "thief"]
        for l in thieves:
            h = l[5] - l[3]
            b = next((b for b in BUCKETS if b[0] <= h < b[1]), None)
            if b is None:
                continue
            total[b] += 1
            best = max(((q[1], iou(q[2:6], l[2:6])) for q in dets if iou(q[2:6], l[2:6]) >= 0.5), default=(0.0, 0.0))
            for t in THR:
                found[b][t] += int(best[0] >= t)
            loose[b] += int(any(q[1] >= 0.5 and iou(q[2:6], l[2:6]) >= 0.2 for q in dets))
        for q in dets:
            m = max((iou(q[2:6], l[2:6]) for l in thieves), default=0.0)
            if m >= 0.2:
                continue
            on_other = max((iou(q[2:6], l[2:6]) for l in others), default=0.0) >= 0.2
            for t in THR:
                if q[1] >= t:
                    (fp_dog if on_other else fp_none)[t] += 1
print(model, feed, when, "frames", frames)
print("box height px      n   " + "  ".join(f">={t:.2f}" for t in THR) + "   any box>=.5 (IoU>=.2)")
for b in BUCKETS:
    n = max(1, total[b])
    print(f"  {b[0]:3d}-{b[1]:3d}      {total[b]:5d}   " + "  ".join(f"{100 * found[b][t] / n:5.1f}%" for t in THR) + f"   {100 * loose[b] / n:5.1f}%")
print("false person boxes per 100 frames:  on dog/other " + "  ".join(f"{100 * fp_dog[t] / max(1, frames):5.2f}" for t in THR)
      + "   on nothing " + "  ".join(f"{100 * fp_none[t] / max(1, frames):5.2f}" for t in THR))
