"""Box refiner on close-ups the zoom net reads report-grade (pick person p>=0.6, IoU>=.5 with the man near the centre):
IoU with the judge's box before and after the refiner, by pose.  python ref_prone.py ZOOM_ONNX REF_ONNX GLOB night [MAX]"""
import sys, glob, gzip, pickle, random, math, os
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev/v129")
from zoom_pose_eval_lib import decode, iou
import importlib.util
spec = importlib.util.spec_from_file_location("A", "/root/swarm_dev/v129/drone_agent.py"); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
zm, refm, pattern, when = sys.argv[1:5]
cap = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 9
ANY_IN = os.environ.get("ANY_IN", "0") == "1"
zs = ort.InferenceSession(zm, providers=["CPUExecutionProvider"])
ref = A.Refiner.__new__(A.Refiner); ref.session = ort.InferenceSession(refm, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)}); random.Random(5).shuffle(files); files = files[:cap]
res = {}
for f in files:
    d = pickle.load(gzip.open(f, "rb"))
    if when != "all" and d["result"]["night"] != (when == "night"): continue
    for x in d["frames"]:
        if x["image"] != "zoom": continue
        img = np.asarray(x["img"]); H, W = img.shape[:2]
        imgf = img.astype(np.float32) / 255.0
        dets = None
        for l in x["labels"]:
            if l[0] != "thief" or not (l[6] or ANY_IN): continue
            b = l[2:6]
            if math.hypot((b[0] + b[2]) / 2 - W / 2, (b[1] + b[3]) / 2 - H / 2) > 0.25 * W: continue
            w, h = b[2] - b[0], b[3] - b[1]
            sh = "upright" if h > 1.5 * w else ("flat" if w > 1.3 * h else "squat")
            if dets is None:
                dets = decode(zs.run(None, {"x": np.ascontiguousarray(imgf.transpose(2, 0, 1)[None])})[0][0])
            near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
            best = max(near, key=lambda q: q[1], default=None)
            if best is None or best[0] != 0 or best[1] < 0.6: continue
            i0 = iou(best[2:], b)
            if i0 < 0.3: continue
            rf = ref.refine(imgf, tuple(best[2:]))
            i1 = iou(rf[0], b) if rf is not None else i0
            r = res.setdefault(sh, [])
            r.append((i0, i1))
for sh, r in res.items():
    a = np.array(r)
    print(f"{sh:8s} n {len(a):4d}  IoU>=.5 before {100 * np.mean(a[:, 0] >= .5):5.1f}%  after refiner {100 * np.mean(a[:, 1] >= .5):5.1f}%   mean IoU {a[:, 0].mean():.3f} -> {a[:, 1].mean():.3f}")
