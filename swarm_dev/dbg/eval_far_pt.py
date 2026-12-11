"""dbg/eval_far.py on the GPU, from torch weights: a wide detector's recall by how tall the man is in the frame.

  python dbg/eval_far_pt.py WEIGHTS.pt WIDTH "GLOB[,GLOB]" FEED [night|day|all] [MAX_FILES] [OUT.json]

Same buckets and columns as eval_far.py (share of thieves found at a score with IoU >= 0.5; false person boxes per
100 frames on a dog / on nothing).  OUT.json also keeps the counts, for a paired comparison of two models.
"""
import glob, gzip, json, pickle, sys, random
import numpy as np, torch
sys.path.insert(0, "/root/swarm_dev")
from det import Net, decode

weights, width, pattern, feed = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
when = sys.argv[5] if len(sys.argv) > 5 else "all"
cap = int(sys.argv[6]) if len(sys.argv) > 6 else 10 ** 9
out_json = sys.argv[7] if len(sys.argv) > 7 else None
dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)})
random.Random(3).shuffle(files); files = files[:cap]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


BUCKETS = ((6, 10), (10, 14), (14, 20), (20, 30), (30, 50), (50, 999))
THR = (0.35, 0.5, 0.6, 0.75)
found = {b: {t: 0 for t in THR} for b in BUCKETS}; loose = {b: 0 for b in BUCKETS}; total = {b: 0 for b in BUCKETS}
fp_dog = {t: 0 for t in THR}; fp_none = {t: 0 for t in THR}; frames = 0
model = None
per_man = []                      # (file, frame index, thief id, height, best score with IoU >= 0.5)
for f in files:
    try:
        d = pickle.load(gzip.open(f, "rb"))
    except Exception:  # noqa: BLE001
        continue
    if when != "all" and d["result"]["night"] != (when == "night"):
        continue
    fr = [x for x in d["frames"] if x["image"] == "feed" and x["feed"] == feed]
    if not fr:
        continue
    if model is None:
        img0 = np.asarray(fr[0]["img"]); in_ch = 1 if img0.ndim == 2 else img0.shape[2]
        model = Net(in_ch=in_ch, w=width).to(dev)
        model.load_state_dict(torch.load(weights, map_location=dev)); model.eval()
    outs = []
    with torch.no_grad():
        for i in range(0, len(fr), 16):
            x = np.stack([(np.asarray(q["img"], dtype=np.float32) / 255.0).reshape(q["img"].shape[0], q["img"].shape[1], -1).transpose(2, 0, 1)
                          for q in fr[i:i + 16]])
            outs += list(model(torch.from_numpy(np.ascontiguousarray(x)).to(dev)).float().cpu().numpy())
    for k, (x, out) in enumerate(zip(fr, outs)):
        frames += 1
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
            per_man.append((f.split("/")[-1], k, l[1], float(h), float(best[0])))
        for q in dets:
            m = max((iou(q[2:6], l[2:6]) for l in thieves), default=0.0)
            if m >= 0.2:
                continue
            on_other = max((iou(q[2:6], l[2:6]) for l in others), default=0.0) >= 0.2
            for t in THR:
                if q[1] >= t:
                    (fp_dog if on_other else fp_none)[t] += 1
print(weights, feed, when, "files", len(files), "frames", frames)
print("box height px      n   " + "  ".join(f">={t:.2f}" for t in THR) + "   any box>=.5 (IoU>=.2)")
for b in BUCKETS:
    n = max(1, total[b])
    print(f"  {b[0]:3d}-{b[1]:3d}      {total[b]:5d}   " + "  ".join(f"{100 * found[b][t] / n:5.1f}%" for t in THR) + f"   {100 * loose[b] / n:5.1f}%")
print("false person boxes per 100 frames:  on dog/other " + "  ".join(f"{100 * fp_dog[t] / max(1, frames):5.2f}" for t in THR)
      + "   on nothing " + "  ".join(f"{100 * fp_none[t] / max(1, frames):5.2f}" for t in THR))
if out_json:
    json.dump(dict(weights=weights, frames=frames, total={str(b): total[b] for b in BUCKETS},
                   found={str(b): found[b] for b in BUCKETS}, fp_dog=fp_dog, fp_none=fp_none, per_man=per_man), open(out_json, "w"))
