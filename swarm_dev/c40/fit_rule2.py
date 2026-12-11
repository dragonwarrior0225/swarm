"""Fit P(same man) with the seen-apart flag as a feature (v42+ logs: cands carry last_xy and reach gap).
  python c40/fit_rule2.py DIR [DIR...]"""
import json, sys, glob, os, collections
import numpy as np
GS = 6.0
rows = [json.load(open(f)) for d in sys.argv[1:] for f in glob.glob(os.path.join(d, "*.json"))]
X, Y, G = [], [], []
reads = []
for r in rows:
    men = []
    for x in r["reads"]:
        if x.get("cands") and isinstance(x["true"], int):
            known = x["true"] in [m for m in men if isinstance(m, int)]
            cs = []
            for c in x["cands"]:
                k, d, dist, dt, rdist, rdt, runner, apart = c[:8]
                gap = c[9] if len(c) > 9 else dist - (2.0 * dt + 4.0)
                if k >= len(men) or d is None or gap > GS:
                    continue
                feat = (d, dist, dt, float(r["night"]), float(runner), float(apart))
                cs.append(feat)
                if isinstance(men[k], int):
                    X.append(feat); Y.append(int(men[k] == x["true"])); G.append(r["seed"])
            reads.append((r["seed"], known, cs))
        if x.get("report"):
            men.append(x["true"])
X, Y = np.array(X, dtype=float), np.array(Y)
print(len(rows), "seeds,", len(Y), "pairs in reach,", int(Y.sum()), "same;", len(reads), "sightings,", sum(k for _, k, _ in reads), "known")
def feats(X):
    d, dist, dt, night, runner, apart = X.T
    reach = np.where(runner > 0, 7.0, 2.0) * dt + 4.0
    return np.column_stack([np.ones(len(X)), d, np.log1p(dist), np.log1p(dt), night, d * night,
                            np.log1p(dist) - np.log1p(reach), apart])
def fit(F, Y, l2=1e-2):
    w = np.zeros(F.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - Y) + l2 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
F = feats(X)
us = np.unique(G); rng = np.random.default_rng(0); rng.shuffle(us)
fold = {s: i % 5 for i, s in enumerate(us)}
fo = np.array([fold[s] for s in G])
for name, cols in (("no apart", list(range(7))), ("apart feat", list(range(8)))):
    for thr in (0.4, 0.5, 0.6):
        rep = held = 0
        for k in range(5):
            w = fit(F[fo != k][:, cols], Y[fo != k])
            for seed, known, cs in reads:
                if fold.get(seed, -1) != k: continue
                same = bool(cs) and bool((1 / (1 + np.exp(-feats(np.array(cs, dtype=float))[:, cols] @ w))).max() > thr)
                rep += int(known and not same); held += int(same and not known)
        print(f"  {name:10s} thr {thr}: repeats {rep}, new men held {held}, total {rep + held}")
# hard veto on apart (as v42) for comparison
rep = held = 0
for k in range(5):
    w = fit(F[fo != k][:, :7], Y[fo != k])
    for seed, known, cs in reads:
        if fold.get(seed, -1) != k: continue
        cs2 = [c for c in cs if c[5] == 0]
        same = bool(cs2) and bool((1 / (1 + np.exp(-feats(np.array(cs2, dtype=float))[:, :7] @ w))).max() > 0.5)
        rep += int(known and not same); held += int(same and not known)
print(f"  hard veto  thr 0.5: repeats {rep}, new men held {held}, total {rep + held}")
w = fit(F, Y)
print("weights (1, d, log1p(m), log1p(s), night, d*night, log1p(m)-log1p(reach), apart):", ",".join(f"{v:.3f}" for v in w))
