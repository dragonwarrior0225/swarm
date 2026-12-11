"""Precision of reporting straight from a thermal frame: every person detection >= thr on recorded night thermal frames,
judged as the simulator would judge a report with that box.
  python thermal_prec.py MODEL "GLOB[,GLOB]" [MAX_FILES] [SEED]"""
import glob, gzip, pickle, sys, random, collections
import numpy as np, onnxruntime as ort
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
from det import decode
model, pattern = sys.argv[1], sys.argv[2]
cap = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
so = ort.SessionOptions(); so.intra_op_num_threads = 6
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
files = sorted({f for p in pattern.split(",") for f in glob.glob(p)}); random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 3).shuffle(files); files = files[:cap]
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
THR = (0.6, 0.75, 0.85, 0.9, 0.95)
HB = ((0, 14), (14, 20), (20, 30), (30, 50), (50, 999))
C = {t: collections.Counter() for t in THR}
CH = {t: collections.Counter() for t in THR}
frames = 0; kinds = collections.Counter(); nfiles = 0
men = collections.Counter(); found = {t: collections.Counter() for t in THR}
for f in files:
    try: d = pickle.load(gzip.open(f, "rb"))
    except Exception: continue
    if not d["result"]["night"]: continue
    nfiles += 1
    for x in d["frames"]:
        if x["image"] != "feed" or x["feed"] != "thermal": continue
        frames += 1
        img = np.asarray(x["img"], dtype=np.float32) / 255.0
        if img.ndim == 2: img = img[:, :, None]
        dets = decode(sess.run(None, {"x": np.ascontiguousarray(img.transpose(2, 0, 1)[None])})[0][0])
        labs = x["labels"]
        for l in labs: kinds[l[0]] += 1
        for l in labs:
            if l[0] != "thief" or not l[6]: continue
            h = l[5] - l[3]; hb = next(b for b in HB if b[0] <= max(h, l[4] - l[2]) < b[1])
            men[hb] += 1
            best = max((q[1] for q in dets if q[0] == 0 and iou(q[2:6], l[2:6]) >= 0.5), default=0.0)
            for t in THR: found[t][hb] += int(best >= t)
        for q in dets:
            if q[0] != 0: continue
            m = max(((iou(q[2:6], l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
            # the judge: the object the box overlaps most, if IoU >= 0.5
            if m[1] is not None and m[0] >= 0.5:
                v = ("valid" if m[1][6] else "thief outside") if m[1][0] == "thief" else "wrong class: " + m[1][0]
            elif m[1] is not None and m[0] >= 0.1:
                v = "bad box on a " + m[1][0]
            else:
                v = "nothing there"
            hq = q[5] - q[3]; hb = next(b for b in HB if b[0] <= max(hq, q[4] - q[2]) < b[1])
            for t in THR:
                if q[1] >= t:
                    C[t][v] += 1
                    if v != "valid" and v != "thief outside": CH[t][(v.split(":")[0], hb)] += 1
print(model, "night files", nfiles, "thermal frames", frames, "labels", dict(kinds))
for t in THR:
    tot = sum(C[t].values()); bad = tot - C[t]["valid"] - C[t]["thief outside"]
    print(f" person >= {t}: {tot:6d} boxes | valid {C[t]['valid']:6d} | thief outside {C[t]['thief outside']:5d} | FALSE {bad:4d} ({100 * bad / max(1, tot):.2f}% ; {100 * bad / max(1, frames):.3f} per 100 frames)  ",
          {k: v for k, v in C[t].items() if k not in ("valid", "thief outside")})
    print("       false by box size:", dict(sorted(CH[t].items(), key=lambda z: -z[1])[:8]))
    print("       men inside found with IoU>=0.5: " + "  ".join(f"{b[0]}-{b[1]}px {100 * found[t][b] / max(1, men[b]):.0f}% of {men[b]}" for b in HB))
