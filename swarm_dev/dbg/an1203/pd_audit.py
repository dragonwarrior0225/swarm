"""Close-ups: person score p and dog score near the centre, against what is really at the centre.
  python3 pd_audit.py [DIR,DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
dirs = (sys.argv[1] if len(sys.argv) > 1 else "fn_v100").split(",")
rows = []
for D in dirs:
  for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); night = r["night"]
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    for x in r["reads"]:
        if "labs" not in x: continue
        cen = [l for l in x["labs"] if math.hypot((l[2] + l[4]) / 2 - 320, (l[3] + l[5]) / 2 - 240) < 160]
        th = [l for l in cen if l[0] == "thief"]; dg = [l for l in cen if l[0] == "dog"]; ot = [l for l in cen if l[0] not in ("thief", "dog")]
        truth = "man+dog" if th and dg else "man" if th else "dog" if dg else "other" if ot else "nothing"
        k = max(th, key=lambda l: (l[4]-l[2])*(l[5]-l[3]))[1] if th else None
        inside = any(l[6] for l in th)
        rows.append((night, truth, x.get("p", 0.0), x.get("dog", 0.0), x.get("cls", -1), x.get("zoom", 0.0), k is not None and k not in got, inside, r["seed"], k, x["t"]))
for night in (False, True):
    R = [x for x in rows if x[0] == night]
    print("==== NIGHT" if night else "==== DAY", "close-ups", len(R), collections.Counter(x[1] for x in R))
    print("  cells: (person p band) x (dog q band) -> counts by truth [man / dog / other+nothing]")
    pb = [(0, 0.3), (0.3, 0.45), (0.45, 0.6), (0.6, 0.8), (0.8, 1.01)]
    qb = [(0, 0.3), (0.3, 0.5), (0.5, 0.6), (0.6, 0.8), (0.8, 1.01)]
    print("            " + "".join(f"q {a:.2f}-{b:.2f}      " for a, b in qb))
    for a, b in pb:
        line = f"  p {a:.2f}-{b:.2f} "
        for c, d in qb:
            sel = [x for x in R if a <= x[2] < b and c <= x[3] < d]
            m = sum(1 for x in sel if x[1] in ("man", "man+dog")); dg = sum(1 for x in sel if x[1] == "dog"); o = len(sel) - m - dg
            line += f" {m:4d}/{dg:4d}/{o:3d}   "
        print(line)
    # the rule: best cls != person and best >= 0.6 -> dead
    dead = [x for x in R if x[4] not in (-1, 0) and x[5] >= 0.6]
    print("  dead rule fires:", len(dead), collections.Counter(x[1] for x in dead), "| on men finally missed:", len({(x[8], x[9]) for x in dead if x[6] and x[1].startswith("man")}))
    dm = [x for x in dead if x[1].startswith("man")]
    print("   men killed: p>=0.6:", sum(1 for x in dm if x[2] >= 0.6), " p 0.45-0.6:", sum(1 for x in dm if 0.45 <= x[2] < 0.6), " p<0.45:", sum(1 for x in dm if x[2] < 0.45))
    # person not best although p >= thr
    thr = 0.6
    nb = [x for x in R if x[2] >= thr and x[4] != 0]
    print(f"  p >= {thr} but a non-person box scores higher:", len(nb), collections.Counter(x[1] for x in nb))
    # proposed: dead only when q >= 0.6 and p < q - 0.25 (or no person box)
    for margin in (0.1, 0.2, 0.3):
        keep = [x for x in dead if x[2] >= x[5] - margin and x[2] >= 0.45]
        print(f"   spared by 'person within {margin} of the dog score and p>=0.45':", len(keep), collections.Counter(x[1] for x in keep))
