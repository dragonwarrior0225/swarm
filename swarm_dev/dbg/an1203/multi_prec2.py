"""Close-ups holding a thief box (IoU>=0.5 with a person box near the centre): the OTHER person boxes of the image
(>= thr, >= 40 px, clear of the edge and of the middle box) judged as a report would be.
  python multi_prec.py "GLOB[,GLOB]" night|day MAX_FILES"""
import sys, glob, gzip, pickle, random, math, collections
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
from zoom_pose_eval_lib import decode, iou
pattern, when, cap = sys.argv[1], sys.argv[2], int(sys.argv[3])
so = ort.SessionOptions(); so.intra_op_num_threads = 6
sess = ort.InferenceSession("/root/swarm_dev/v100/model_zoom.onnx", so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)}); random.Random(7).shuffle(files); files = files[:cap]
def gap(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2])); dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)
C = {t: collections.Counter() for t in (0.6, 0.75)}
nz = 0; nmid = 0
for f in files:
    try: d = pickle.load(gzip.open(f, "rb"))
    except Exception: continue
    if when != "all" and d["result"]["night"] != (when == "night"): continue
    for x in d["frames"]:
        if x["image"] != "zoom": continue
        nz += 1
        img = np.asarray(x["img"]); H, W = img.shape[:2]
        inp = np.ascontiguousarray((img.astype(np.float32) / 255.0).transpose(2, 0, 1)[None])
        dets = decode(sess.run(None, {"x": inp})[0][0])
        near = [q for q in dets if q[0] == 0 and math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
        mid = max(near, key=lambda q: q[1], default=None)
        if mid is None or mid[1] < 0.6: continue
        nmid += 1
        labs = x["labels"]
        for t in C:
            kept = []
            for q in sorted(dets, key=lambda q: -q[1]):
                if q[0] != 0 or q[1] < t: continue
                box = q[2:6]
                def clash(a, b):
                    if iou(a, b) >= 0.2: return True
                    ca = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2); cb = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
                    return (b[0] <= ca[0] <= b[2] and b[1] <= ca[1] <= b[3]) or (a[0] <= cb[0] <= a[2] and a[1] <= cb[1] <= a[3])
                if clash(box, mid[2:6]) or any(clash(box, k) for k in kept): continue
                touching = gap(box, mid[2:6]) < 6 or any(gap(box, k) < 6 for k in kept)
                if min(box[0], box[1]) < 4 or box[2] > W - 4 or box[3] > H - 4: continue
                if max(box[3] - box[1], box[2] - box[0]) < 40: continue
                if any(z[0] != 0 and z[1] >= 0.5 and iou(z[2:6], box) >= 0.3 for z in dets): continue
                kept.append(box)
                m = max(((iou(box, l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
                if m[1] is not None and m[0] >= 0.5:
                    v = "a thief, good box" if m[1][0] == "thief" else "wrong class: " + m[1][0]
                elif m[1] is not None and m[0] >= 0.1: v = "bad box on a " + m[1][0]
                else: v = "nothing there"
                C[t][(v, 'touching' if touching else 'clear')] += 1
print(pattern, when, "close-ups", nz, "with a confident middle person", nmid)
for t in C: print("  other boxes >=", t, {str(k): v for k, v in C[t].items()})
