"""For each missed man of a collect202 run: what held his detections back, and the stage timing.
  python dbg/n200_miss.py DIR"""
import collections, glob, json, os, sys
D = sys.argv[1]


def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0, min(a[3], b[3]) - max(a[1], b[1])); s = w * h
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0


tot = collections.Counter()
for f in sorted(glob.glob(os.path.join(D, "*.json"))):
    r = json.load(open(f)); nf = r.get("nframes") or []
    if not nf:
        continue
    tf = {x["fid"]: x for x in r["tframes"]}
    st = [(x["t"], x["stage"]) for x in nf]
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    bad = r["threats"] - len(got) > 0 or r["fa"] or r["coverage"] < 0.97 or not r["landed"]
    if not bad:
        continue
    print("==", r["seed"][:10], "men", r["threats"], "cov", round(r["coverage"], 3), r["end"], "loop from", next((a[0] for a in st if a[1] == "loop"), None),
          "home from", next((a[0] for a in st if a[1] == "home"), None), "last", st[-1][0], "| verdicts", r["verdicts"])
    print("   log:", [(x["t"], x["what"], x.get("why") or x.get("to") or x.get("entered") or x.get("proof")) for x in r["nlog"] if x["what"] not in ("look", "look end", "again")][:14])
    for k in range(r["threats"]):
        if k in got:
            continue
        why = collections.Counter(); first_in = None
        for i, x in enumerate(nf):
            t = tf.get(i + 1)
            if not t:
                continue
            for lab in t["labs"]:
                if lab[0] == "thief" and lab[1] == k and lab[6]:
                    if first_in is None: first_in = x["t"]
                    m = max(((iou(lab[2:6], d[2:6]), d) for d in x["dets"] if d[0] == 0), default=(0, None), key=lambda z: z[0])
                    why["no det" if m[0] < 0.5 else str(m[1][11])] += 1
        top = why.most_common(1)[0][0] if why else "never in a frame"
        cand = {k2: v for k2, v in why.items() if k2 not in ("no det", "score", "small", "edge", "hits")}
        main = max(cand, key=cand.get) if cand else top
        tot[main] += 1
        hr = ((r.get("hear") or {}).get(str(k)) or {}).get("first_hear") or {}
        print("   MISS man", k, "first in frame inside", first_in, "| heard", hr.get("t"), hr.get("reaction"), "|", dict(why))
print("main reason per missed man:", dict(tot))
