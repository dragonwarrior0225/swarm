"""Replay box refiners on saved report close-ups (collect101 .shots.npz): share of report boxes at IoU >= 0.5 with a
thief's judge box, raw zoom box vs each refiner.  python replay_ref.py MODEL.onnx [MODEL2.onnx ...] -- DIR [DIR ...]"""
import sys, json, glob, os, importlib.util
import numpy as np
spec = importlib.util.spec_from_file_location("A", "/root/swarm_dev/v100/drone_agent.py"); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
args = sys.argv[1:]; k = args.index("--"); models, dirs = args[:k], args[k + 1:]
refs = [A.Refiner(os.path.abspath(m)) for m in models]
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
rows = []
for d in dirs:
    for f in sorted(glob.glob(f"{d}/*.json")):
        sf = f.replace(".json", ".shots.npz")
        if not os.path.exists(sf): continue
        r = json.load(open(f)); z = np.load(sf); idx = list(z["idx"])
        for i, x in enumerate(r["reads"]):
            if not x.get("report") or i not in idx or x.get("box") is None: continue
            th = [l[2:6] for l in x.get("labs", []) if l[0] == "thief"]
            img = z["img"][idx.index(i)].astype(np.float32) / 255.0
            box = tuple(x["box"])
            out = [max((iou(box, t) for t in th), default=0.0)]
            for rf in refs:
                res = rf.refine(img, box)
                nb = res[0] if res is not None else box
                out.append(max((iou(nb, t) for t in th), default=0.0))
            sent = x["ref"][0] if x.get("refined") else box
            rows.append((r["night"], max((iou(sent, t) for t in th), default=0.0), *out))
a = np.array(rows, dtype=float)
names = ["sent(v100)", "raw"] + [os.path.basename(os.path.dirname(m)) or m for m in models]
for sel, lab in ((np.ones(len(a), bool), "all"), (a[:, 0] == 1, "night"), (a[:, 0] == 0, "day")):
    b = a[sel]
    print(f"{lab:5s} n {len(b)}  " + "  ".join(f"{n}: bad {int((b[:, j + 1] < 0.5).sum())}" for j, n in enumerate(names)))
for j, n in enumerate(names[2:]):
    col = a[:, j + 3]; base = a[:, 2]; v = a[:, 1]
    print(f"{n}: vs raw fixed {int(((col >= .5) & (base < .5)).sum())} broke {int(((col < .5) & (base >= .5)).sum())} | vs sent fixed {int(((col >= .5) & (v < .5)).sum())} broke {int(((col < .5) & (v >= .5)).sum())}")
