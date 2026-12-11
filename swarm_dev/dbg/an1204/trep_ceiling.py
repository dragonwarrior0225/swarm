"""Thermal person boxes in a dark-mode run (collect132/150 logs): precision by score, and how many of the men the run
missed had plain thermal boxes (the ceiling of reporting on the thermal frame).   python trep_ceiling.py DIR [LIST_KEYS]"""
import json, glob, os, sys, collections
import numpy as np
sys.path.insert(0, "/root/swarm_dev/dbg/an1203"); os.chdir("/root/swarm_dev")
from causes_split import cause
D = sys.argv[1]
P = collections.defaultdict(collections.Counter); MEN = collections.defaultdict(list); nonth = collections.Counter(); seeds = collections.Counter()
runs_bad = collections.Counter()
for f in glob.glob(f"c40/{D}/*.json"):
    try:
        r = json.load(open(f))
    except Exception:
        continue
    if "tdets" not in r:
        continue
    kind_seed = "theft" if r.get("threats") else "empty"; seeds[kind_seed] += 1
    per = collections.defaultdict(list); bad_t = []
    for t, sc, h, w, kind, iou, man, inside, hag, box in r["tdets"]:
        if not (10.0 <= hag <= 24.0):
            continue
        b = "0.85+" if sc >= 0.85 else "0.80-0.85" if sc >= 0.8 else "0.70-0.80" if sc >= 0.7 else "0.60-0.70"
        ok = kind == "thief" and iou >= 0.5 and inside
        P[(kind_seed, b)]["valid" if ok else ("thief outside" if kind == "thief" and iou >= 0.5 else "bad box on a thief" if kind == "thief" else str(kind))] += 1
        if ok:
            per[man].append((t, sc))
        elif sc >= 0.8 and not (kind == "thief"):
            bad_t.append(t)
    # runs of 2 bad strong boxes within 3 s (what a 2-hit rule would report wrongly)
    bad_t.sort()
    runs_bad[kind_seed] += sum(1 for a, b2 in zip(bad_t, bad_t[1:]) if b2 - a <= 3.0)
    if r.get("threats"):
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for th, st in r["stages"].items():
            k = int(th)
            if k in got or sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0:
                continue
            v = per.get(k, [])
            MEN[cause(r, k)].append((sum(1 for t, sc in v if sc >= 0.85), sum(1 for t, sc in v if sc >= 0.8), len(v)))
print(D, dict(seeds))
for ks in ("theft", "empty"):
    for b in ("0.85+", "0.80-0.85", "0.70-0.80", "0.60-0.70"):
        c = P[(ks, b)]
        if c:
            print(f"   {ks} seeds, thermal person boxes {b}: " + "  ".join(f"{k} {v}" for k, v in c.most_common()))
    print(f"   {ks} seeds: pairs of strong (>= 0.8) boxes not on a thief within 3 s: {runs_bad[ks]}")
print("missed men by cause: n | with >= 2 valid boxes >= 0.85 | >= 2 at >= 0.8 | >= 1 at >= 0.6 | none")
for ca, v in sorted(MEN.items(), key=lambda kv: -len(kv[1])):
    print(f"   {ca:16s} {len(v):3d} | {sum(a[0] >= 2 for a in v):3d} | {sum(a[1] >= 2 for a in v):3d} | {sum(a[2] >= 1 for a in v):3d} | {sum(a[2] == 0 for a in v):3d}")
