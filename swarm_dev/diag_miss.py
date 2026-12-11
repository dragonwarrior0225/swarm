"""Per-thief visibility and detector score in recorded seeds (development only).

usage: python diag_miss.py logs/rec_v3/seed_*.pkl.gz
For every thief inside the fence: frames of the detection feed (colour by day, thermal at night) that show him, his
largest box height, how many of those frames lie in the near part of the frame, and the detector's best score on him.
"""
import gzip
import pickle
import sys

import numpy as np

sys.path.insert(0, ".")
import importlib.util

spec = importlib.util.spec_from_file_location("a", "agent_v3.py")
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
dets = (A.Detector("model_night.onnx"), A.Detector("model_day.onnx"))


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


for f in sys.argv[1:]:
    d = pickle.load(gzip.open(f))
    r = d["result"]
    night = r["night"]
    feed = "thermal" if night else "colour"
    men = {}
    for fr in d["frames"]:
        if fr["image"] != "feed" or fr["feed"] != feed:
            continue
        thieves = [l for l in fr["labels"] if l[0] == "thief" and l[6]]
        if not thieves:
            continue
        img = fr["img"].astype(np.float32) / 255.0
        out = dets[0 if night else 1](img)
        H = img.shape[0]
        for kind, ident, l, t, rr, b, inside in thieves:
            m = men.setdefault(ident, dict(frames=0, near=0, maxh=0, best=0.0, best_near=0.0, hag=[]))
            m["frames"] += 1
            near = (t + b) / 2 >= 0.33 * H
            m["near"] += near
            m["maxh"] = max(m["maxh"], b - t)
            m["hag"].append(fr["hag"])
            s = max([d_[1] for d_ in out if d_[0] == 0 and iou(d_[2:], (l, t, rr, b)) >= 0.3] or [0.0])
            m["best"] = max(m["best"], s)
            if near:
                m["best_near"] = max(m["best_near"], s)
    print(f"seed {r['seed']} {'night' if night else 'day'} threats {r['threats']} valid {r['valid']} FA {r['false_alarms']}")
    for ident, m in sorted(men.items()):
        print(f"   thief {ident}: frames {m['frames']:3d} near {m['near']:3d} max_h {m['maxh']:5.1f}px "
              f"best {m['best']:.2f} best_near {m['best_near']:.2f} hag {min(m['hag']):.1f}-{max(m['hag']):.1f}")
    unseen = r["threats"] - len(men)
    if unseen > 0:
        print(f"   {unseen} thief(s) never inside a {feed} frame")
