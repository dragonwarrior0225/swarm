"""Refit P(same man) on v52+ logs with the prototype distance the agent decides on (cands[11]); 5-fold CV by seed,
per-sighting cost = repeats + HOLD_W * holds.  python c40/fit_rule4.py DIR [DIR...]"""
import json, sys, glob, os, math
import numpy as np
HOLD_W = 0.8
rows = [json.load(open(f)) for d in sys.argv[1:] for f in glob.glob(os.path.join(d, "*.json"))]
X, Y, G, reads = [], [], [], []
for r in rows:
    men = []
    for x in r["reads"]:
        if x.get("cands") and isinstance(x["true"], int) and x.get("why") in ("look", "unsure", "close look", "out of reach"):
            known = x["true"] in [m for m in men if isinstance(m, int)]
            cs = []
            for c in x["cands"]:
                if len(c) < 13 or c[11] is None or c[0] >= len(men):
                    continue
                k, d_all, dist, dt = c[0], c[1], c[2], c[3]
                feat = (c[11], d_all, dist, dt, float(r["night"]), float(c[6]), float(c[7]))
                cs.append(feat)
                if isinstance(men[k], int):
                    X.append(feat); Y.append(int(men[k] == x["true"])); G.append(r["seed"])
            reads.append((r["seed"], known, cs))
        if x.get("report"):
            men.append(x["true"])
X, Y = np.array(X, dtype=float), np.array(Y)
print(len(rows), "seeds,", len(Y), "pairs,", int(Y.sum()), "same;", len(reads), "sightings,", sum(k for _, k, _ in reads), "known")
def feats(X, fs):
    d, dall, dist, dt, night, runner, apart = X.T
    reach = np.where(runner > 0, 7.0, 2.0) * dt + 4.0
    cols = [np.ones(len(X)), d, np.log1p(dist), np.log1p(dt), night, d * night, np.log1p(dist) - np.log1p(reach), apart]
    if "speed" in fs:
        sp = dist / (dt + 3.0)
        cols += [np.minimum(sp, 3.0), np.maximum(sp - 1.0, 0.0)]
    if "dall" in fs:
        cols += [np.minimum(dall, 1.5)]
    return np.column_stack(cols)
def fit(F, Y, l2=1e-2):
    w = np.zeros(F.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - Y) + l2 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + l2 * np.eye(len(w)); w -= np.linalg.solve(H, g)
    return w
us = np.unique(G); rng = np.random.default_rng(0); rng.shuffle(us); fold = {s: i % 5 for i, s in enumerate(us)}
fo = np.array([fold[s] for s in G])
for fs in ("", "speed", "speed dall"):
    for thr in (0.2, 0.3, 0.4, 0.5):
        rep = held = 0
        for k in range(5):
            w = fit(feats(X[fo != k], fs), Y[fo != k])
            for seed, known, cs in reads:
                if fold.get(seed, -1) != k: continue
                same = bool(cs) and bool((1 / (1 + np.exp(-feats(np.array(cs, dtype=float), fs) @ w))).max() > thr)
                rep += int(known and not same); held += int(same and not known)
        print(f"feats '{fs}' thr {thr}: repeats {rep}, held {held}, cost {rep + HOLD_W * held:.1f}")
    print("   weights:", ",".join(f"{v:.3f}" for v in fit(feats(X, fs), Y)))
# the rule as the agent ran it (cands[12] = its p, cut 0.5 on the shifted scale)
rep = held = 0
for seed, known, cs in reads:
    pass
