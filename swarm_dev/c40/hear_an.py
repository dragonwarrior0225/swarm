"""Hearing stories (collect99): for every man who entered, whether a picture showed him before he first heard the
drone, how far it was, and how that relates to being reported.  python c40/hear_an.py DIR [DIR_B]"""
import json, glob, sys, collections, os
import numpy as np
def load(d):
    out = {}
    for f in glob.glob(f"/root/swarm_dev/c40/{d}/*.json"):
        r = json.load(open(f))
        out[os.path.basename(f)] = r
    return out
A = load(sys.argv[1])
for name, R in ((sys.argv[1], A),):
    C = collections.Counter(); dists = collections.defaultdict(list)
    for s, r in R.items():
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for k, st in r["stages"].items():
            if sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
            h = r.get("hear", {}).get(k, {})
            fh = h.get("first_hear")
            rep = int(k) in got
            if fh is None:
                cat = "never heard"
            elif fh["seen_before"]:
                cat = "seen before hearing"
            else:
                cat = "HEARD before seen"
            reac = fh["reaction"] if fh else "-"
            C[(cat, "reported" if rep else "MISSED")] += 1
            C[(cat, reac, "reported" if rep else "MISSED")] += 1
            if fh: dists[(cat, rep)].append((fh["dist"], fh["reach"]))
    print(name, len(R), "seeds")
    for k in sorted(C, key=str): print("  ", k, C[k])
    for k, v in sorted(dists.items(), key=str):
        a = np.array(v); print("  ", k, "hear dist med %.1f reach med %.1f" % tuple(np.median(a, 0)))
