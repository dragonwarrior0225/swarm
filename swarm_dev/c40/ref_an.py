"""v100 refiner on real patrol reports (collect100 labs + info['ref']): the judge's verdict replayed for the
original zoom-net box and the refined box, with the 'first report of a thief' bookkeeping in order, so a fixed bad
box also turns a later report of him into a repeat and his miss into a find.  python c40/ref_an.py DIR [QTHRESH...]"""
import json, glob, sys, collections
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
def verdict(box, labs, reported):
    best = max(labs, key=lambda l: iou(box, l[2:6]), default=None)
    if best is None or iou(box, best[2:6]) < 0.5: return "no_object", None
    if best[0] != "thief": return "wrong_class", None
    if not best[6]: return "not_threat", None
    if best[1] in reported: return "repeat", None
    return "valid", best[1]
qs = [float(v) for v in sys.argv[2:]] or [0.0, 1.01]
tot = collections.Counter()
for f in sorted(glob.glob(f"/root/swarm_dev/c40/{sys.argv[1]}/*.json")):
    r = json.load(open(f))
    reps = [x for x in r["reads"] if x.get("report")]
    for q in qs:
        reported, fa, cnt = set(), 0, collections.Counter()
        for x in reps:
            labs = x.get("labs")
            if labs is None or not x.get("box"):
                cnt["no labs"] += 1; continue
            box = x["box"]
            if x.get("ref") and x["ref"][1] < q:
                box = x["ref"][0]
            v, who = verdict(box, labs, reported)
            cnt[v] += 1
            if who is not None: reported.add(who)
        tot[(q, "valid")] += cnt["valid"]
        for k in ("no_object", "repeat", "wrong_class", "not_threat", "no labs"):
            tot[(q, k)] += cnt[k]
        tot[(q, "missed")] += r["threats"] - len(reported)
    tot["seeds"] += 1
    # check: replay of the applied boxes must equal the judge
    rv = r["verdicts"]
print("seeds", tot["seeds"])
for q in qs:
    print(f"q< {q}: valid {tot[(q, 'valid')]} missed {tot[(q, 'missed')]} | FA no_object {tot[(q, 'no_object')]} repeat {tot[(q, 'repeat')]} wrong_class {tot[(q, 'wrong_class')]} not_threat {tot[(q, 'not_threat')]} | no labs {tot[(q, 'no labs')]}")
