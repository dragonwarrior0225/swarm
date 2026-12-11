"""Colour close-up look distance (the agent's own re-ID net) between a confirmed close-up and each ledger man, by truth,
from the v100 baseline logs: same man / another man; and for the decisions taken (right holds, wrong holds, repeats).
  python look_stats.py [DIRS]"""
import json, glob, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
DIRS = sys.argv[1] if len(sys.argv) > 1 else "a100,f5_v100,f6_v100"
pairs = collections.defaultdict(list)      # (daynight, same) -> d
dec = collections.defaultdict(list)
nseed = collections.Counter()
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("threats") or "reads" not in r:
            continue
        dn = "night" if r["night"] else "day"
        nseed[dn] += 1
        men = []                              # true thief per ledger man, in report order
        valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        missed = set(range(int(r["threats"]))) - valid
        for x in r["reads"]:
            if "who" not in x:
                continue
            Tq = x.get("true")
            thief = isinstance(Tq, int)
            if thief:
                for c in x.get("cands") or []:
                    k = c[0]
                    if k < len(men) and men[k] is not None and c[1] is not None:
                        pairs[(dn, int(men[k] == Tq))].append(c[1])
            who = x.get("who")
            if isinstance(who, int) and who < len(men) and thief and men[who] is not None:
                c = next((c for c in (x.get("cands") or []) if c[0] == who), None)
                cls = "right hold" if men[who] == Tq else ("WRONG hold, man never got" if (Tq in missed and Tq not in men) else "wrong hold, other")
                dec[(dn, cls)].append((None if c is None else c[1], x.get("p_same"), x.get("why")))
            if x.get("report"):
                if thief:
                    cls = "REPEAT report" if Tq in men else "new report"
                    ds = [c[1] for c in (x.get("cands") or []) if c[0] < len(men) and c[1] is not None and men[c[0]] == Tq]
                    dec[(dn, cls)].append((min(ds) if ds else None, x.get("p_same"), x.get("why")))
                men.append(Tq if thief else None)
print("theft seeds:", dict(nseed))
for dn in ("day", "night"):
    print(dn)
    for same in (1, 0):
        d = np.array(pairs[(dn, same)])
        if len(d):
            print(f"   close-up vs ledger man, {'SAME man ' if same else 'OTHER man'}: n {len(d):5d}  d 5/25/50/75/95%: " + " ".join(f"{q:.2f}" for q in np.quantile(d, [.05, .25, .5, .75, .95])))
    a, b = np.array(pairs[(dn, 1)]), np.array(pairs[(dn, 0)])
    if len(a) and len(b):
        allv = np.concatenate([a, b]); rk = allv.argsort().argsort()
        auc = (rk[len(a):].sum() - len(b) * (len(b) - 1) / 2) / (len(a) * len(b))
        print(f"   AUC same vs other: {auc:.3f};  other men below the same-man 90% level: {np.mean(b < np.quantile(a, 0.9)):.3f}")
    for cls in ("right hold", "WRONG hold, man never got", "wrong hold, other", "new report", "REPEAT report"):
        v = dec[(dn, cls)]
        d = [x[0] for x in v if x[0] is not None]
        why = collections.Counter(x[2] for x in v)
        print(f"   {cls:28s} n {len(v):5d} ({len(v) * (400.0 / max(1, nseed[dn])):6.1f} per 2000)  colour d 10/50/90%: "
              + (" ".join(f"{q:.2f}" for q in np.quantile(d, [.1, .5, .9])) if d else "-") + f"   why {dict(why.most_common(4))}")
