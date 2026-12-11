"""Night stand-off patrol: when the patrol HOLDS a figure back because a reported man could be it, how often is the figure
really a new man?  Per held track of every night-patrol flight on disk: the true man, whether he had been reported by then,
whether he was reported in the end.   python3 dbg/an1207/held.py [DIR ...]"""
import json, os, sys, glob, collections
import numpy as np
os.chdir("/root/swarm_dev")
dirs = sys.argv[1:] or ["c40/h3_v215", "c40/h1_v213"]

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0

rows = []      # one per (flight, track) that was held at least once
flights = 0
for D in dirs:
    for f in sorted(glob.glob(f"{D}/*.json")):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if "truth_reports" not in r or r.get("mode") != "night" or not r.get("nframes"):
            continue
        flights += 1
        rep_t = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q.get("who"):
                rep_t.setdefault(q["who"]["thief"], q["t"])
        n_rep_at = sorted(q["t"] for q in r["truth_reports"])
        labs = {x["t"]: x["labs"] for x in r.get("tframes") or []}
        tracks = {}
        for fr in r["nframes"]:
            L = labs.get(fr["t"])
            if L is None:
                continue
            for d in fr["dets"]:
                tid, why = d[9], d[11]
                if tid < 0 or d[0] != 0:
                    continue
                best = max(((iou(d[2:6], l[2:6]), l) for l in L), default=(0, None), key=lambda z: z[0])
                who = (best[1][0], best[1][1]) if best[0] >= 0.5 else ("none", -1)
                T = tracks.setdefault(tid, dict(held=0, n=0, who=collections.Counter(), t_first_held=None, why=collections.Counter(), px=[], r=[], stage=collections.Counter()))
                T["n"] += 1; T["who"][who] += 1; T["why"][str(why)] += 1
                if why == "held":
                    T["held"] += 1
                    T["px"].append(d[5] - d[3]); T["r"].append(d[8]); T["stage"][fr["stage"]] += 1
                    if T["t_first_held"] is None:
                        T["t_first_held"] = fr["t"]
        for tid, T in tracks.items():
            if not T["held"]:
                continue
            who, _n = T["who"].most_common(1)[0]
            kind, k = who
            row = dict(dir=D, seed=os.path.basename(f)[:-5], tid=tid, held=T["held"], n=T["n"], kind=kind, k=k, t=T["t_first_held"],
                       px=float(np.median(T["px"])), r=float(np.median(T["r"])), stage=T["stage"].most_common(1)[0][0],
                       n_rep_before=sum(1 for t in n_rep_at if t < T["t_first_held"]), threats=int(r["threats"]))
            if kind == "thief":
                row["rep_before"] = k in rep_t and rep_t[k] < T["t_first_held"]
                row["rep_ever"] = k in rep_t
            rows.append(row)
print(f"night-patrol flights {flights} | held tracks {len(rows)}")
th = [x for x in rows if x["kind"] == "thief"]
print(f"  on a thief: {len(th)} tracks | already reported by then (the hold was right): {sum(x['rep_before'] for x in th)}"
      f" | not yet reported: {sum(not x['rep_before'] for x in th)} (of these reported later anyway {sum((not x['rep_before']) and x['rep_ever'] for x in th)}, never {sum(not x['rep_ever'] for x in th)})")
print(f"  on something else: {dict(collections.Counter(x['kind'] for x in rows if x['kind'] != 'thief'))}")
# distinct men: per (flight, thief) the outcome over his held tracks
men = collections.defaultdict(list)
for x in th:
    men[(x["dir"], x["seed"], x["k"])].append(x)
new_first = [v for v in men.values() if not min(v, key=lambda x: x["t"])["rep_before"]]
print(f"  distinct men held at least once: {len(men)} | held BEFORE any report of them: {len(new_first)} (never reported: {sum(not v[0]['rep_ever'] for v in new_first)})")
def table(name, key, sel):
    c = collections.defaultdict(lambda: [0, 0])
    for x in sel:
        c[key(x)][0 if x["rep_before"] else 1] += 1
    print(f"  by {name}: " + " | ".join(f"{k}: same {a} new {b} ({100 * b / max(1, a + b):.0f}% new)" for k, (a, b) in sorted(c.items(), key=lambda z: str(z[0]))))
long = [x for x in th if x["held"] >= 3]
print(f"held on >= 3 frames: {len(long)} tracks")
table("reports made before", lambda x: min(3, x["n_rep_before"]), long)
table("stage", lambda x: x["stage"], long)
table("crew size", lambda x: x["threats"], long)
table("frames held", lambda x: "3-9" if x["held"] < 10 else "10-29" if x["held"] < 30 else "30+", long)
table("height px", lambda x: "<20" if x["px"] < 20 else "20-30" if x["px"] < 30 else "30+", long)
table("dir", lambda x: x["dir"], long)
json.dump(rows, open("dbg/an1207/held_rows.json", "w"))
