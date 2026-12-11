"""Close-ups whose best central box is a non-person >= 0.6 (the track is then dead): what was really there?
  python3 dead_audit.py [DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
C = {True: collections.Counter(), False: collections.Counter()}
missed_dead = {True: set(), False: set()}; allmiss = {True: 0, False: 0}
ex = []
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); night = r["night"]
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    allmiss[night] += r["missed"]
    for x in r["reads"]:
        if x.get("cls", -1) in (-1, 0) or x.get("zoom", 0) < 0.6 or x.get("p", 0) >= (0.6 if not night else 0.45): continue
        # truth near the centre of the close-up
        cen = [l for l in x.get("labs", []) if math.hypot((l[2] + l[4]) / 2 - 320, (l[3] + l[5]) / 2 - 240) < 160]
        th = [l for l in cen if l[0] == "thief"]
        other = [l for l in cen if l[0] != "thief"]
        if th:
            l = max(th, key=lambda l: (l[4] - l[2]) * (l[5] - l[3]))
            k = l[1]; h = l[5] - l[3]; w = l[4] - l[2]
            # his state at that time
            row = min(r["timeline"], key=lambda row: abs(row[0] - x["t"]))
            m = row[2 + k] if len(row) > 2 + k else None
            st = (m[5] or m[2]) if m else "?"
            key = "thief " + ("inside" if l[6] else "outside")
            C[night][key] += 1
            C[night]["  his state: " + st] += 1
            C[night]["  box " + ("flat (w>1.3h)" if w > 1.3 * h else "squarish" if w > 0.7 * h else "upright")] += 1
            if k not in got:
                missed_dead[night].add((r["seed"], k))
            ex.append((night, str(r["seed"])[:8], k, x["t"], x["cls"], x["zoom"], x.get("p"), round(w), round(h), st, k in got, bool(other)))
        elif other:
            C[night]["decoy/other: " + other[0][0]] += 1
        else:
            C[night]["nothing labelled near the centre"] += 1
for night in (False, True):
    print("NIGHT" if night else "DAY", "kills:", sum(v for k, v in C[night].items() if not k.startswith("  ")), "| missed men in these logs", allmiss[night],
          "| missed men whose track was killed this way", len(missed_dead[night]))
    for k, v in sorted(C[night].items(), key=lambda z: (z[0].startswith("  "), -z[1])): print(f"   {k:45s} {v}")
for e in ex[:40]: print("  ", e)
