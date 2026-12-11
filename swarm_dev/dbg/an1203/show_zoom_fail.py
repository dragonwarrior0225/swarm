"""Grid of night close-ups of men lying flat (box >= MINPX) that the zoom net does NOT read report-grade at p>=0.6:
the judge's box green, the agent's pick red (with its class/score).  python show_zoom_fail.py MODEL GLOB OUT_PNG [MINPX]"""
import sys, glob, gzip, pickle, random, math
import numpy as np, onnxruntime as ort, cv2
from zoom_pose_eval_lib import decode, iou
model, pattern, out = sys.argv[1], sys.argv[2], sys.argv[3]
minpx = int(sys.argv[4]) if len(sys.argv) > 4 else 120
maxpx = int(sys.argv[5]) if len(sys.argv) > 5 else 9999
sess = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
files = sorted(glob.glob(pattern)); random.Random(1).shuffle(files)
tiles = []; info = []
for f in files:
    d = pickle.load(gzip.open(f, "rb"))
    for x in d["frames"]:
        if x["image"] != "zoom": continue
        img = np.asarray(x["img"]); H, W = img.shape[:2]
        for l in x["labels"]:
            if l[0] != "thief": continue
            b = l[2:6]; w, h = b[2] - b[0], b[3] - b[1]
            if math.hypot((b[0] + b[2]) / 2 - W / 2, (b[1] + b[3]) / 2 - H / 2) > 0.25 * W: continue
            if not (w > 1.3 * h and minpx <= max(w, h) < maxpx): continue
            dets = decode(sess.run(None, {"x": np.ascontiguousarray((img.astype(np.float32) / 255).transpose(2, 0, 1)[None])})[0][0])
            near = [q for q in dets if math.hypot((q[2] + q[4]) / 2 - W / 2, (q[3] + q[5]) / 2 - H / 2) < 0.25 * W]
            best = max(near, key=lambda q: q[1], default=None)
            ok = best is not None and best[0] == 0 and best[1] >= 0.6 and iou(best[2:], b) >= 0.5
            if ok: continue
            t = cv2.cvtColor(img, cv2.COLOR_RGB2BGR).copy()
            cv2.rectangle(t, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 255, 0), 2)
            if best is not None:
                cv2.rectangle(t, (int(best[2]), int(best[3])), (int(best[4]), int(best[5])), (0, 0, 255), 2)
                cv2.putText(t, f"c{best[0]} {best[1]:.2f} iou {iou(best[2:], b):.2f}", (5, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            cv2.putText(t, f"r {x.get('range')} lab {l[1]}", (5, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            tiles.append(cv2.resize(t, (320, 240)))
            info.append((f.split('/')[-1], x.get("range"), l[:6], None if best is None else (best[0], round(best[1], 2), round(iou(best[2:], b), 2))))
    if len(tiles) >= 16: break
tiles = tiles[:16]
while len(tiles) < 16: tiles.append(np.zeros((240, 320, 3), np.uint8))
grid = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, 16, 4)])
cv2.imwrite(out, grid)
for i in info[:16]: print(i)
