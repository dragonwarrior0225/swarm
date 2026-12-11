"""Wide-detector recall by what the man is doing, from dbg/collect78.py runs: a man counts as found in a frame when a
detection overlaps him (IoU >= 0.3) as a person at >= the agent's candidate score, or as a big "dog" (a man lying
flat) at >= 0.45. By day only colour frames are read; at night thermal, and colour through the night colour net.
  python c40/prone_recall.py DIR"""
import json, glob, sys, collections
CAND = {"det0": 0.35, "det1": 0.35, "ncol": 0.5}


def kind(stage, reacting):
    if "hide" in stage or reacting == "hide":
        return "hide (flat)"
    if "run" in stage or reacting == "run":
        return "run"
    if "freeze" in stage:
        return "freeze"
    if stage in ("cutting cable", "pulling cable"):
        return "work"
    if stage == "lookout":
        return "lookout"
    return "walk/other"


agg = collections.defaultdict(lambda: [0, 0, 0])
men = collections.defaultdict(lambda: [0, 0])
for f in glob.glob(f"{sys.argv[1]}/*.json"):
    r = json.load(open(f))
    for t, man, feed, night, w, h, stage, reacting, hears, dist, net, iou, cls, score in r["rows"]:
        if net is None or max(w, h) < 10:
            continue
        found_p = iou >= 0.3 and cls == 0 and score >= CAND[net]
        found_d = iou >= 0.3 and cls == 1 and score >= 0.45
        size = "10-20" if max(w, h) < 20 else "20-40" if max(w, h) < 40 else "40+"
        key = ("night" if night else "day", feed, kind(stage, reacting), size)
        a = agg[key]; a[0] += 1; a[1] += found_p; a[2] += found_d
for key in sorted(agg):
    n, p, d = agg[key]
    if n >= 15:
        print(f"{key[0]:5s} {key[1]:7s} {key[2]:12s} {key[3]:6s} frames {n:5d}  person {p / n:.2f}  dog {d / n:.2f}  either {(p + d) / n:.2f}")
