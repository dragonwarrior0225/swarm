"""Same-man rule with interaction terms (look x time, look x distance), seed-level cross-validation, on hold_feats output.
python3 dbg/an1209d/refit2.py HOLDS.json [...]   Counts are per decision, first-order (no replay)."""
import json, math, sys
import numpy as np
rows = [r for f in sys.argv[1:] for r in json.load(open(f))]
W0 = (9.448, -5.478, -1.248, 0.482, -0.169, 1.204, 0.728, 3.985, -1.359, -0.141)

def f0(d, dist, dt, apart, runner):
    reach = (7.0 if runner else 2.0) * dt + 4.0
    sp = dist / (dt + 3.0)
    return [1.0, d, math.log1p(dist), math.log1p(dt), 0.0, 0.0, math.log1p(dist) - math.log1p(reach), float(apart), min(sp, 3.0), max(sp - 1.0, 0.0)]

def f1(d, dist, dt, apart, runner):
    ld, lt = math.log1p(dist), math.log1p(dt)
    sp = dist / (dt + 3.0)
    return [1.0, d, ld, lt, d * lt, d * ld, ld * lt, min(d, 0.5), max(d - 0.5, 0.0), float(apart), min(sp, 3.0), float(runner)]

dec = []
for r in rows:
    cs = [c for c in r["cands"] if c.get("d") is not None and c.get("p") is not None]
    if not cs or r["why"] in ("reopen look", "first", "no look"):
        continue
    dec.append((r["seed"], [(c["d"], c["dist"], c["dt"], c["apart"], c["runner"], int(c["same"])) for c in cs]))
seeds = sorted({d[0] for d in dec})
print("decisions", len(dec), "seeds", len(seeds))

def fit(X, y, l2):
    w = np.zeros(X.shape[1])
    for _ in range(80):
        q = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        H = (X * (q * (1 - q))[:, None]).T @ X + l2 * np.eye(X.shape[1])
        w -= np.linalg.solve(H, X.T @ (q - y) + l2 * w)
    return w

def score(decs, pf, thr):
    wh = wn = 0
    for _s, cs in decs:
        ps = [pf(c) for c in cs]
        k = int(np.argmax(ps))
        if ps[k] > thr: wh += not cs[k][5]
        else: wn += any(c[5] for c in cs)
    return wh, wn

p0 = lambda c: 1 / (1 + math.exp(-max(-50, min(50, float(np.dot(W0, f0(*c[:5])))))))
for thr in (0.5, 0.85):
    print(f"shipped weights thr {thr}: wrong holds %d, wrong news %d" % score(dec, p0, thr))
rng = np.random.default_rng(3); perm = rng.permutation(len(seeds)); fold = {seeds[i]: k % 5 for k, i in enumerate(perm)}
for name, ff in (("same features", f0), ("with interactions", f1)):
    for l2 in (1.0, 5.0):
        res = {}
        for k in range(5):
            tr = [c for d in dec if fold[d[0]] != k for c in d[1]]
            X = np.array([ff(*c[:5]) for c in tr]); y = np.array([c[5] for c in tr], dtype=float)
            keep = [i for i in range(X.shape[1]) if X[:, i].std() > 0 or i == 0]
            w = np.zeros(X.shape[1]); w[keep] = fit(X[:, keep], y, l2)
            pf = lambda c, w=w: 1 / (1 + math.exp(-max(-50, min(50, float(np.dot(w, ff(*c[:5])))))))
            for thr in (0.3, 0.5, 0.7, 0.85, 0.93):
                a, b = score([d for d in dec if fold[d[0]] == k], pf, thr)
                res[thr] = (res.get(thr, (0, 0))[0] + a, res.get(thr, (0, 0))[1] + b)
        print(name, "l2", l2, " | ".join(f"thr {t}: {a}+{b}" for t, (a, b) in res.items()))
