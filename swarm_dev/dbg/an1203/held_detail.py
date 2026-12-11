"""Wrong holds of an unreported mate (v100 logs): by rule, time since the report of the man he was held as, look
distance, ground distance, co-visibility flag.  Also the same split for right holds, to see what separates them."""
import json, glob, os, collections, statistics
os.chdir("/root/swarm_dev")
seen = set(); rows = []
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        ledger = []
        for x in r["reads"]:
            if "why" not in x: continue
            true = x.get("true")
            if x.get("report"):
                ledger.append((true, x["t"], x.get("xy")))
            elif isinstance(x.get("who"), int) and x["who"] < len(ledger) and isinstance(true, int):
                rep_true, t0, xy0 = ledger[x["who"]]
                kind = "right" if rep_true == true else ("WRONG" if true not in [l[0] for l in ledger] else "other")
                c = next((c for c in x.get("cands", []) if c[0] == x["who"]), None)
                # was the true reported man (rep_true) in this very close-up too?
                both = sum(1 for l in x.get("labs", []) if l[0] == "thief") >= 2
                rows.append(dict(night=r["night"], kind=kind, why=x["why"], gap=x["t"] - t0, d=None if c is None else c[1],
                                 dist=None if c is None else c[2], dt=None if c is None else c[3], apart=None if c is None else c[7],
                                 p=x.get("p"), both=both, crew=r["threats"], lg=bool(x.get("lg")), zooms=x.get("zooms")))
for night in (False, True):
    R = [q for q in rows if q["night"] == night]
    print("NIGHT" if night else "DAY")
    for kind in ("WRONG", "right"):
        K = [q for q in R if q["kind"] == kind]
        print(f"  held {kind}: {len(K)}")
        for why in ("close look", "look", "reopen look"):
            W = [q for q in K if q["why"] == why]
            if not W: continue
            ds = [q["d"] for q in W if q["d"] is not None]; dist = [q["dist"] for q in W if q["dist"] is not None]
            dts = [q["dt"] for q in W if q["dt"] is not None]
            print(f"     {why:12s} n {len(W):4d}  d med {statistics.median(ds):.2f}  dist med {statistics.median(dist):5.1f} m  "
                  f"dt-since-seen med {statistics.median(dts):5.1f} s  apart(covis) {sum(bool(q['apart']) for q in W):3d}  "
                  f"2+ men in the image {sum(q['both'] for q in W):3d}  during linger {sum(q['lg'] for q in W):3d}")
    W = [q for q in R if q["kind"] == "WRONG"]; Rg = [q for q in R if q["kind"] == "right"]
    for lo, hi in ((0, 2), (2, 5), (5, 10), (10, 20), (20, 999)):
        a = sum(1 for q in W if q["dist"] is not None and lo <= q["dist"] < hi); b = sum(1 for q in Rg if q["dist"] is not None and lo <= q["dist"] < hi)
        print(f"     distance from his last known place {lo:3d}-{hi:3d} m: wrong {a:3d}  right {b:4d}  ({100 * a / max(1, a + b):.1f}% wrong)")
    for lo, hi in ((0, 1), (1, 3), (3, 10), (10, 30), (30, 999)):
        a = sum(1 for q in W if q["dt"] is not None and lo <= q["dt"] < hi); b = sum(1 for q in Rg if q["dt"] is not None and lo <= q["dt"] < hi)
        print(f"     time since he was last seen {lo:3d}-{hi:3d} s: wrong {a:3d}  right {b:4d}  ({100 * a / max(1, a + b):.1f}% wrong)")
