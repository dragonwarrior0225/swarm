"""Why v215 still loses men on dark nights: per missed man of the confirmation flights (c40/h3_v215, and h1's v213 flights),
what stood between him and a report.  python3 dbg/an1207/miss215.py"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm215.json")); h1 = json.load(open("c40/confirm161.json"))

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0

def load(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    return r if "truth_reports" in r else None

rows = [load(f"c40/h3_v215/{s}.json") for s in plan["dark_theft"]] + [load(f"c40/h1_v213/{s}.json") for s in h1["dark_theft_fresh"]]
rows = [r for r in rows if r is not None and r.get("mode") == "night"]
why_all = collections.Counter(); detail = []; fa = collections.Counter(); men = 0; missed = 0
for r in rows:
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    fa.update(q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid")
    men += int(r["threats"])
    nf = {x["t"]: x for x in r.get("nframes") or []}
    for k in range(int(r["threats"])):
        if k in valid:
            continue
        missed += 1
        why = collections.Counter(); px = []; rng = []; stage = collections.Counter()
        for fr in r.get("tframes") or []:
            lab = [l for l in fr["labs"] if l[0] == "thief" and l[1] == k]
            if not lab or not lab[0][6]:
                continue
            l = lab[0]; px.append(l[5] - l[3])
            a = nf.get(fr["t"]); det = None
            if a:
                stage[a.get("stage")] += 1
                best = max(a["dets"], key=lambda d: iou(d[2:6], l[2:6]), default=None)
                if best is not None and iou(best[2:6], l[2:6]) >= 0.5:
                    det = best
            why["not detected"] += det is None
            if det is not None:
                why[det[11] if det[11] else "taken for a reported man"] += 1
        st = r["stages"].get(str(k), {})
        inside = sum(c for s2, c in st.items() if not s2.startswith("out:"))
        acts = collections.Counter()
        for s2, c in st.items():
            acts[s2.split(":")[-1] if ":" in s2 else s2] += c
        if inside == 0:
            cause = "never inside while flying"
        elif not px:
            cause = "never in a thermal frame while inside"
        else:
            big = [w for w in why if w != "not detected"]
            found = sum(why[w] for w in big)
            if found < 4:
                m = int(np.median(px))
                cause = "seen but not detected: " + ("< 10 px" if m < 10 else "10-14 px" if m < 14 else "14-20 px" if m < 20 else "20-30 px" if m < 30 else ">= 30 px")
            else:
                cause = "detected, " + str(max(big, key=lambda w: why[w]))
        why_all[cause] += 1
        detail.append((cause, len(px), int(np.median(px)) if px else 0, inside, dict(st), dict(why), dict(stage)))
print(f"night-patrol flights {len(rows)} | men {men} | missed {missed} | false alarms {dict(fa)}")
for c, n in why_all.most_common():
    print(f"  {n:3d}  {c}")
if os.environ.get("V"):
    for d in sorted(detail, key=lambda d: d[0]):
        print(d)
