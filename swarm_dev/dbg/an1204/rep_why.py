"""v100 baseline logs: reports by order (first / later), truth (valid new man, repeat, not a thief) and the rule that made
them, by day/night and lone/crew; plus mistakes per seed by crew size.
  python rep_why.py [DIRS]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
DIRS = sys.argv[1] if len(sys.argv) > 1 else "a100,f5_v100,f6_v100"
C = collections.Counter(); nseed = collections.Counter(); mist = collections.Counter()
ex = collections.defaultdict(list)
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("threats") or "reads" not in r:
            continue
        dn = "night" if r["night"] else "day"; crew = "lone" if int(r["threats"]) == 1 else "crew"
        nseed[(dn, crew)] += 1
        valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        mist[(dn, crew, "missed")] += int(r["threats"]) - len(valid)
        for q in r["truth_reports"]:
            if q["verdict"] != "valid":
                mist[(dn, crew, "FA " + str(q["verdict"]))] += 1
        men = []
        for x in r["reads"]:
            if not x.get("report"):
                continue
            Tq = x.get("true"); thief = isinstance(Tq, int)
            kind = "not a thief" if not thief else ("REPEAT" if Tq in men else "valid")
            order = "first" if not men else "later"
            C[(dn, crew, order, kind, str(x.get("why")))] += 1
            if kind == "REPEAT":
                ex[(dn, crew)].append((os.path.basename(f)[:8], round(x.get("t", 0), 1), x.get("why"), x.get("p_same")))
            men.append(Tq if thief else None)
print("theft seeds:", dict(nseed))
for dn in ("day", "night"):
    for crew in ("lone", "crew"):
        n = nseed[(dn, crew)]
        print(f"\n{dn} {crew}: {n} seeds; mistakes/seed {sum(v for k, v in mist.items() if k[:2] == (dn, crew)) / max(1, n):.3f}  "
              + "  ".join(f"{k[2]} {v} ({v / max(1, n):.3f})" for k, v in sorted(mist.items()) if k[:2] == (dn, crew)))
        for order in ("first", "later"):
            rows = {k: v for k, v in C.items() if k[:3] == (dn, crew, order)}
            tot = collections.Counter()
            for k, v in rows.items():
                tot[k[3]] += v
            print(f"   {order} reports: " + "  ".join(f"{k} {v}" for k, v in tot.items()))
            whys = sorted({k[4] for k in rows})
            for w in whys:
                print(f"        {w:26s} valid {rows.get((dn, crew, order, 'valid', w), 0):5d}  REPEAT {rows.get((dn, crew, order, 'REPEAT', w), 0):4d}  not a thief {rows.get((dn, crew, order, 'not a thief', w), 0):4d}")
