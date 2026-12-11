"""Look distance of same-man and other-man pairs by the ranges the reference and the query were taken from.
  python c40/dpairs.py DIR [DIR...]"""
import json, glob, sys, math
import numpy as np
rows = []
for d in sys.argv[1:]:
    for f in glob.glob(f"/root/swarm_dev/c40/{d}/*.json"):
        r = json.load(open(f))
        men = []          # per ledger index: (truth, range of the report close-up)
        for x in r["reads"]:
            dr, xy = x.get("drone"), x.get("xy")
            rng = math.hypot(dr[0] - xy[0], dr[1] - xy[1]) if dr and xy else None
            if x.get("cands") and isinstance(x.get("true"), int) and x.get("inside") is not False:
                for c in x["cands"]:
                    k = int(c[0])
                    if k < len(men) and c[1] is not None and isinstance(men[k][0], int):
                        rows.append(dict(night=r["night"], same=men[k][0] == x["true"], d=c[1], ref=men[k][1], q=rng, dist=c[2], dt=c[3],
                                         p=c[12] if len(c) > 12 else None, why=x.get("why"), who=x.get("who")))
            if x.get("report"):
                men.append((x.get("true"), rng))
print(len(rows), "pairs")
def auc(S, D):
    if not S or not D: return float("nan")
    S, D = np.array(S), np.array(D)
    return float((S[:, None] < D[None, :]).mean() + 0.5 * (S[:, None] == D[None, :]).mean())
for night in (False, True):
    R = [x for x in rows if x["night"] == night and x["ref"] is not None and x["q"] is not None]
    print("NIGHT" if night else "DAY", len(R))
    for name, sel in (("ref near (<45 m), query near", lambda x: x["ref"] < 45 and x["q"] < 45), ("ref far (>=45), query near", lambda x: x["ref"] >= 45 and x["q"] < 45),
                      ("ref near, query far", lambda x: x["ref"] < 45 and x["q"] >= 45), ("ref far, query far", lambda x: x["ref"] >= 45 and x["q"] >= 45)):
        S = [x["d"] for x in R if sel(x) and x["same"]]; D = [x["d"] for x in R if sel(x) and not x["same"]]
        q = lambda v: "-" if not v else "%.2f/%.2f/%.2f" % tuple(np.percentile(v, [25, 50, 75]))
        print(f"   {name:30s} same n {len(S):4d} d q25/50/75 {q(S):16s} | other n {len(D):4d} {q(D):16s} | AUC {auc(S, D):.3f}")
