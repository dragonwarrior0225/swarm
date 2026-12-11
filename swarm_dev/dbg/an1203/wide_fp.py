"""Wide-net false detections on recorded night frames: person boxes (and big 'dog' boxes, the PRONE rule) at the agent's
candidate score that overlap no thief/dog label (IoU < 0.1).  python wide_fp.py FEED THR "GLOB" MODEL [MODEL...]"""
import sys, glob, gzip, pickle
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev")
from det import decode
from zoom_pose_eval_lib import iou
feed, thr, pattern = sys.argv[1], float(sys.argv[2]), sys.argv[3]
models = sys.argv[4:]
so = ort.SessionOptions(); so.intra_op_num_threads = 8
sess = [ort.InferenceSession(m, so, providers=["CPUExecutionProvider"]) for m in models]
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
fp = [0] * len(models); fpd = [0] * len(models); n = 0
for f in files:
    d = pickle.load(gzip.open(f, "rb"))
    if not d["result"]["night"]: continue
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != feed: continue
        n += 1
        img = np.asarray(x["img"]).astype(np.float32) / 255.0
        inp = img[None, None] if img.ndim == 2 else img.transpose(2, 0, 1)[None]
        if img.ndim == 3 and img.shape[2] == 1: inp = img.transpose(2, 0, 1)[None]
        labs = [l[2:6] for l in x["labels"] if l[0] in ("thief", "dog")]
        for i, s in enumerate(sess):
            for q in decode(s.run(None, {"x": np.ascontiguousarray(inp)})[0][0]):
                if q[1] < thr or q[0] not in (0, 1): continue
                if any(iou(q[2:], b) >= 0.1 for b in labs): continue
                if q[0] == 0: fp[i] += 1
                elif q[1] >= max(thr, 0.45): fpd[i] += 1
print(feed, "night frames", n, "thr", thr)
for i, m in enumerate(models):
    print(f"  {m:60s} person false detections {fp[i]:4d}   'dog' >= max(thr,.45) on nothing {fpd[i]:4d}")
