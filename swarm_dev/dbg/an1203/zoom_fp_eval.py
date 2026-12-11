"""Close-up false readings: on recorded close-ups with NO man (thief label of any kind) near the centre, how often the
agent's pick (the most confident box near the centre) is a person at p >= thr (a report-grade reading of nothing),
next to the share of close-ups of a man inside that read report-grade.  Several models on the same frames.
  python zoom_fp_eval.py "GLOB[,GLOB]" night|day|all MAX_FILES MODEL [MODEL ...]"""
import sys, glob, gzip, pickle, random, math
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
from zoom_pose_eval_lib import decode, iou

pattern, when, cap = sys.argv[1], sys.argv[2], int(sys.argv[3])
models = sys.argv[4:]
so = ort.SessionOptions(); so.intra_op_num_threads = 8
sess = [ort.InferenceSession(m, so, providers=["CPUExecutionProvider"]) for m in models]
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)}); random.Random(5).shuffle(files); files = files[:cap]
THR = (0.45, 0.6)
empty = 0; man = 0
fp = [[0] * len(THR) for _ in models]; tp = [[0] * len(THR) for _ in models]
dogpick = [0] * len(models)
for f in files:
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:
        continue
    if when != "all" and d["result"]["night"] != (when == "night"):
        continue
    for x in d["frames"]:
        if x["image"] != "zoom":
            continue
        img = np.asarray(x["img"]); H, W = img.shape[:2]
        centre = [l for l in x["labels"] if l[0] == "thief"
                  and math.hypot((l[2] + l[4]) / 2 - W / 2, (l[3] + l[5]) / 2 - H / 2) < 0.25 * W]
        inside = [l for l in centre if l[6]]
        if centre and not inside:
            continue
        inp = np.ascontiguousarray((img.astype(np.float32) / 255.0).transpose(2, 0, 1)[None])
        if centre:
            man += 1
        else:
            empty += 1
        for i, s in enumerate(sess):
            dets = decode(s.run(None, {"x": inp})[0][0])
            near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
            best = max(near, key=lambda q: q[1], default=None)
            for j, t in enumerate(THR):
                if best is None or best[0] != 0 or best[1] < t:
                    continue
                if centre:
                    tp[i][j] += int(any(iou(best[2:], l[2:6]) >= 0.5 for l in inside))
                else:
                    fp[i][j] += 1
print(f"{pattern} {when}: close-ups of nothing {empty}, of a man inside {man}")
for i, m in enumerate(models):
    print(f"  {m:40s} " + "  ".join(f"p>={t}: nothing read as a man {fp[i][j]:4d} ({100 * fp[i][j] / max(1, empty):4.1f}%)  "
                                     f"man report-grade {100 * tp[i][j] / max(1, man):5.1f}%" for j, t in enumerate(THR)))
