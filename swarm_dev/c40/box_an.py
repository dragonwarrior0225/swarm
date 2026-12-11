"""Report boxes vs the judge's tight boxes (collect100 'labs'): what the bad boxes sat on, and box rules replayed
exactly (a box change alters only its own verdict).  python c40/box_an.py DIR"""
import json, glob, sys, math, collections
import numpy as np
f7 = 240.0 / math.tan(math.radians(9.033002516053719) / 2.0)
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
rows = []
for fn in sorted(glob.glob(f"/root/swarm_dev/c40/{sys.argv[1]}/*.json")):
    r = json.load(open(fn))
    reps = [x for x in r["reads"] if x.get("report")]
    for x, q in zip(reps, r["truth_reports"]):
        b = x.get("box"); labs = x.get("labs")
        if not b or labs is None or x.get("dep") is None: continue
        hor = math.dist(x["drone"], x.get("zxy") or x["xy"])
        slant = hor / max(0.2, math.cos(math.radians(x["dep"])))
        exp = f7 * 1.75 / max(5.0, slant)
        best = max(labs, key=lambda l: iou(b, l[2:6]), default=None)
        th = [l for l in labs if l[0] == "thief"]
        near_th = max(th, key=lambda l: iou(b, l[2:6]), default=None)
        rows.append(dict(seed=r["seed"] % 100000, night=r["night"], v=q["verdict"], box=b, exp=exp, p=x.get("p"),
                         best=best, biou=iou(b, best[2:6]) if best else 0.0, th=near_th, tiou=iou(b, near_th[2:6]) if near_th else 0.0))
print(len(rows), "reports", collections.Counter(q["v"] for q in rows))
for q in rows:
    if q["v"] != "no_object": continue
    b, t = q["box"], q["th"]
    print("NO_OBJ", q["seed"], "N" if q["night"] else "D", "p %.2f" % q["p"], "box", [round(v) for v in b], "h %.0f exp %.0f" % (b[3] - b[1], q["exp"]),
          "| nearest thief", None if t is None else [round(v) for v in t[2:6]], "h", None if t is None else round(t[5] - t[3]), "IoU %.2f" % q["tiou"],
          "| best obj", None if q["best"] is None else q["best"][0], "IoU %.2f" % q["biou"])
# rules: extend a short box downward to the expected standing height (head-anchored), various triggers
def rule(q, hr, pmax, mode):
    b = list(q["box"]); h = b[3] - b[1]
    if h >= hr * q["exp"] or (q["p"] or 0) >= pmax: return b
    if mode == "down": b[3] = b[1] + q["exp"] * 0.95
    elif mode == "centre":
        c = (b[1] + b[3]) / 2; b[1], b[3] = c - q["exp"] * 0.475, c + q["exp"] * 0.475
    return b
for night in (False, True):
    for hr in (0.5, 0.6, 0.7):
        for pmax in (0.8, 1.01):
            for mode in ("down", "centre"):
                fixed = broke = 0
                for q in rows:
                    if q["night"] != night: continue
                    nb = rule(q, hr, pmax, mode)
                    if nb == q["box"]: continue
                    t = q["th"]
                    ok_new = t is not None and iou(nb, t[2:6]) >= 0.5
                    if q["v"] == "no_object" and ok_new: fixed += 1
                    if q["v"] == "valid" and not ok_new: broke += 1
                print("N" if night else "D", f"h<{hr}*exp p<{pmax} {mode}: no_object fixed {fixed}, valid broken {broke}")
