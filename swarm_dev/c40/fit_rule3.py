"""Fit P(same man) on v44+ logs, with the view-angle difference to the matched look as a feature.
  python c40/fit_rule3.py DIR [DIR...]      prints CV per-sighting errors for feature sets and the weights of each"""
import json, sys, glob, os
import numpy as np
GS = 6.0
rows = [json.load(open(f)) for d in sys.argv[1:] for f in glob.glob(os.path.join(d, "*.json"))]
X, Y, G, reads = [], [], [], []
for r in rows:
    men = []
    for x in r["reads"]:
        if x.get("cands") and isinstance(x["true"], int):
            known = x["true"] in [m for m in men if isinstance(m, int)]
            cs = []
            for c in x["cands"]:
                k, d, dist, dt, rdist, rdt, runner, apart = c[:8]
                gap = c[9] if len(c) > 9 else dist - (2.0 * dt + 4.0)
                ang = c[10] if len(c) > 10 and c[10] else (0.0, 0.0, 1)
                if k >= len(men) or d is None or gap > GS:
                    continue
                feat = (d, dist, dt, float(r["night"]), float(runner), float(apart), float(ang[0]), float(ang[1]), float(ang[2]))
                cs.append(feat)
                if isinstance(men[k], int):
                    X.append(feat); Y.append(int(men[k] == x["true"])); G.append(r["seed"])
            reads.append((r["seed"], known, cs))
        if x.get("report"):
            men.append(x["true"])
X, Y = np.array(X, dtype=float), np.array(Y)
print(len(rows), "seeds,", len(Y), "pairs in reach,", int(Y.sum()), "same;", len(reads), "sightings,", sum(k for _, k, _ in reads), "known")
def feats(X, fs):
    d, dist, dt, night, runner, apart, a0, a1, nv = X.T
    reach = np.where(runner > 0, 7.0, 2.0) * dt + 4.0
    cols = [np.ones(len(X)), d, np.log1p(dist), np.log1p(dt), night, d * night, np.log1p(dist) - np.log1p(reach), apart]
    if "ang" in fs: cols += [a0 / 10.0, d * a0 / 10.0]
    if "nv" in fs: cols += [np.log(nv)]
    return np.column_stack(cols)
def fit(F, Y, l2=1e-2):
    w = np.zeros(F.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - Y) + l2 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + l2 * np.eye(len(w)); w -= np.linalg.solve(H, g)
    return w
us = np.unique(G); rng = np.random.default_rng(0); rng.shuffle(us); fold = {s: i % 5 for i, s in enumerate(us)}
fo = np.array([fold[s] for s in G])
for fs in ("", "ang", "ang nv"):
    for thr in (0.4, 0.5, 0.6):
        rep = held = 0
        for k in range(5):
            w = fit(feats(X[fo != k], fs), Y[fo != k])
            for seed, known, cs in reads:
                if fold.get(seed, -1) != k: continue
                same = bool(cs) and bool((1 / (1 + np.exp(-feats(np.array(cs, dtype=float), fs) @ w))).max() > thr)
                rep += int(known and not same); held += int(same and not known)
        print(f"  feats '{fs}' thr {thr}: repeats {rep}, held {held}, total {rep + held}")
    print("   weights:", ",".join(f"{v:.3f}" for v in fit(feats(X, fs), Y)))
