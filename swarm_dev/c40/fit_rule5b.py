"""Does knowing how good the close-ups are improve the same-man rule?  5-fold CV by seed on logged candidates.
  python c40/fit_rule5.py DIR [DIR...]
Per sighting cost = repeats + HOLD_W * holds, as fit_rule4. Feature sets add: the query close-up's score and range,
the reported man's own (at his report), whether the two were taken from the same side of 45 m, his number of looks."""
import json, sys, glob, os, math
import numpy as np
HOLD_W = 0.8
rows = [json.load(open(f)) for d in sys.argv[1:] for f in glob.glob(os.path.join("/root/swarm_dev/c40", d, "*.json"))]
X, Y, G, reads = [], [], [], []
def rng_of(x):
    dr, xy = x.get("drone"), x.get("xy")
    return math.hypot(dr[0] - xy[0], dr[1] - xy[1]) if dr and xy else 30.0
for r in rows:
    men = []
    for x in r["reads"]:
        if x.get("cands") and isinstance(x.get("true"), int) and x.get("inside") is not False and x.get("why") in ("look", "unsure", "close look", "out of reach"):
            known = x["true"] in [m[0] for m in men if isinstance(m[0], int)]
            cs = []
            for c in x["cands"]:
                k = int(c[0])
                if k >= len(men) or c[1] is None:
                    continue
                d = c[11] if len(c) > 11 and c[11] is not None else c[1]
                nv = c[10][2] if c[10] else 1
                qb = x.get("box") or [0, 0, 20, 60]; rb = men[k][3]
                feat = (d, c[1], c[2], c[3], float(r["night"]), float(c[6]), float(c[7]), float(x.get("p") or 0.6), rng_of(x), men[k][2], men[k][1], float(nv), float(len(men)), float(c[9]),
                        qb[3] - qb[1], (qb[3] - qb[1]) / max(1.0, qb[2] - qb[0]), rb[3] - rb[1], (rb[3] - rb[1]) / max(1.0, rb[2] - rb[0]))
                cs.append(feat)
                if isinstance(men[k][0], int):
                    X.append(feat); Y.append(int(men[k][0] == x["true"])); G.append(r["seed"])
            reads.append((r["seed"], known, cs, r["night"]))
        if x.get("report"):
            men.append((x.get("true"), rng_of(x), float(x.get("p") or 0.6), x.get("box") or [0, 0, 20, 60]))
X, Y = np.array(X, dtype=float), np.array(Y)
print(len(rows), "seeds,", len(Y), "pairs,", int(Y.sum()), "same;", len(reads), "sightings,", sum(k for _, k, _, _ in reads), "known")
def feats(X, fs):
    d, dall, dist, dt, night, runner, apart, qp, qr, rp, rr, nv, nmen, gap, qh, qa, rh, ra = X.T
    reach = np.where(runner > 0, 7.0, 2.0) * dt + 4.0
    sp = dist / (dt + 3.0)
    cols = [np.ones(len(X)), d, np.log1p(dist), np.log1p(dt), night, d * night, np.log1p(dist) - np.log1p(reach), apart, np.minimum(sp, 3.0), np.maximum(sp - 1.0, 0.0)]
    if "q" in fs:
        lo = np.maximum(0.0, 0.85 - qp); cols += [lo, d * lo]
    if "r" in fs:
        lo = np.maximum(0.0, 0.85 - rp); cols += [lo, d * lo]
    if "k" in fs:
        cross = ((qr > 45) != (rr > 45)).astype(float); cols += [cross, d * cross, (qr > 45).astype(float), d * (qr > 45)]
    if "v" in fs:
        cols += [np.minimum(nv, 4.0), d * np.minimum(nv, 4.0)]
    if "m" in fs:
        cols += [np.minimum(nmen, 4.0)]
    if "b" in fs:
        gq = ((qh >= 90) & (qa >= 2.0)).astype(float); gr = ((rh >= 90) & (ra >= 2.0)).astype(float)
        cols += [gq, gr, gq * gr, d * gq * gr, d * (1 - gq * gr)]
    if "p" in fs:
        qp_ = (qa < 1.1).astype(float); rp_ = (ra < 1.1).astype(float); mis = (qp_ != rp_).astype(float)
        cols += [qp_, mis, d * mis, d * qp_ * rp_]
    if "a" in fs:
        cols += [np.minimum(dall, 1.5)]
    return np.column_stack(cols)
def fit(F, Y, l2=1e-1):
    w = np.zeros(F.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - Y) + l2 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + l2 * np.eye(len(w)); w -= np.linalg.solve(H, g)
    return w
us = np.unique(G); rs = np.random.default_rng(0); rs.shuffle(us); fold = {s: i % 5 for i, s in enumerate(us)}
fo = np.array([fold[s] for s in G])
def cv(fs, model="lr"):
    out = {}
    preds = {}
    for k in range(5):
        tr = fo != k
        if model == "lr":
            w = fit(feats(X[tr], fs), Y[tr]); f = lambda A, w=w: 1 / (1 + np.exp(-feats(A, fs) @ w))
        else:
            from sklearn.ensemble import GradientBoostingClassifier
            m = GradientBoostingClassifier(n_estimators=150, max_depth=3, learning_rate=0.06, subsample=0.8, random_state=0).fit(X[tr], Y[tr]); f = lambda A, m=m: m.predict_proba(A)[:, 1]
        for i, (seed, known, cs, night) in enumerate(reads):
            if fold.get(seed, -1) == k:
                preds[i] = float(f(np.array(cs, dtype=float)).max()) if cs else 0.0
    best = None
    for thr in (0.15, 0.2, 0.25, 0.3, 0.4, 0.5):
        rep = sum(int(reads[i][1] and p <= thr) for i, p in preds.items()); held = sum(int((not reads[i][1]) and p > thr) for i, p in preds.items())
        cost = rep + HOLD_W * held
        if best is None or cost < best[0]:
            best = (cost, thr, rep, held)
    dn = {}
    for night in (False, True):
        rep = sum(int(reads[i][1] and p <= best[1]) for i, p in preds.items() if reads[i][3] == night); held = sum(int((not reads[i][1]) and p > best[1]) for i, p in preds.items() if reads[i][3] == night)
        dn[night] = (rep, held)
    return best, dn
for fs in ("", "p", "pv"):
    b, dn = cv(fs)
    print(f"logistic '{fs:7s}': cost {b[0]:6.1f} at cut {b[1]} (repeats {b[2]}, held {b[3]}) | day {dn[False]} night {dn[True]}")
try:
    b, dn = cv("", "gb")
    print(f"boosted trees, all raw features: cost {b[0]:6.1f} at cut {b[1]} (repeats {b[2]}, held {b[3]}) | day {dn[False]} night {dn[True]}")
except Exception as e:
    print("no sklearn:", e)

# how well the look alone separates, by crop quality of both sides (pairs)
d, dall, dist, dt, night, runner, apart, qp, qr, rp, rr, nv, nmen, gap, qh, qa, rh, ra = X.T
def auc(S, D):
    if not len(S) or not len(D): return float("nan")
    return float((S[:, None] < D[None, :]).mean())
for nm, ngt in (("day", 0.0), ("night", 1.0)):
    for name, sel in (("both upright >= 90 px", (qh >= 90) & (qa >= 2.0) & (rh >= 90) & (ra >= 2.0)), ("both upright >= 130 px", (qh >= 130) & (qa >= 2.0) & (rh >= 130) & (ra >= 2.0)),
                      ("either small or squat", ~((qh >= 90) & (qa >= 2.0) & (rh >= 90) & (ra >= 2.0)))):
        m = sel & (night == ngt)
        S, D = dall[m & (Y == 1)], dall[m & (Y == 0)]
        print(f"  {nm:5s} {name:24s} same {len(S):4d} other {len(D):4d} AUC {auc(S, D):.3f}  other-man pairs with d < 0.5: {100 * (D < 0.5).mean() if len(D) else 0:4.1f}%  same-man pairs with d > 0.7: {100 * (S > 0.7).mean() if len(S) else 0:4.1f}%")

qp_ = qa < 1.1; rp_ = ra < 1.1
print("share of query close-ups lying flat (box wider than tall):", round(float(qp_.mean()), 3), " references:", round(float(rp_.mean()), 3))
for nm, ngt in (("day", 0.0), ("night", 1.0)):
    for name, sel in (("both upright", ~qp_ & ~rp_), ("one flat, one upright", qp_ != rp_), ("both flat", qp_ & rp_)):
        m = sel & (night == ngt)
        S, D = dall[m & (Y == 1)], dall[m & (Y == 0)]
        print(f"  {nm:5s} {name:22s} same {len(S):4d} other {len(D):4d} AUC {auc(S, D):.3f}  same-man d median {np.median(S) if len(S) else 0:.2f} q90 {np.percentile(S, 90) if len(S) else 0:.2f} | other-man d q10 {np.percentile(D, 10) if len(D) else 0:.2f}")
