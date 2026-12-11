"""Close-up nets on held-out zoom frames, decided as the agent does: the strongest detection within a quarter width of
the centre; a person at or above 0.6 is a confirmation, valid when its box has IoU >= 0.5 with a thief's body box.
  python dbg/zoom_cmp.py 'data/c62_val/*.pkl.gz,data/genz_val/*.pkl.gz' MODEL_ONNX..."""
import sys, glob, gzip, pickle, math
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev/dbg")
from size_eval import decode, iou
pats, models = sys.argv[1], sys.argv[2:]
so = ort.SessionOptions(); so.intra_op_num_threads = 4
S = [ort.InferenceSession(m, so, providers=["CPUExecutionProvider"]) for m in models]
R = {m: {"day": [0, 0, 0], "night": [0, 0, 0]} for m in models}   # hits, false, thief frames
for f in sorted({f for p in pats.split(",") for f in glob.glob(p)}):
    with gzip.open(f, "rb") as fh: d = pickle.load(fh)
    w = "night" if d["result"]["night"] else "day"
    for fr in d["frames"]:
        if fr.get("image") != "zoom": continue
        img = fr["img"]; img = img.astype(np.float32) / 255.0 if img.dtype == np.uint8 else img
        H, W = img.shape[:2]
        th = [l for l in fr["labels"] if l[0] == "thief"]
        cen = [l for l in th if l[2] <= W / 2 <= l[4] and l[3] <= H / 2 <= l[5]]
        x = np.ascontiguousarray(np.asarray(img, dtype=np.float32).transpose(2, 0, 1)[None])
        for m, s in zip(models, S):
            dets = decode(s.run(None, {"x": x})[0][0])
            near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
            best = max(near, key=lambda q: q[1], default=None)
            if cen: R[m][w][2] += 1
            if best is not None and best[0] == 0 and best[1] >= 0.6:
                if any(iou(best[2:6], l[2:6]) >= 0.5 for l in th): R[m][w][0] += 1
                else: R[m][w][1] += 1
    del d
for m in models:
    print(m, {k: f"hits {v[0]} false {v[1]} (centred thief frames {v[2]})" for k, v in R[m].items()})
