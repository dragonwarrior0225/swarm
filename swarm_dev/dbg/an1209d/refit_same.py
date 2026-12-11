"""Refit the day same-man rule on logged decisions with truth (output of hold_feats.py), seed-level cross-validation:
  python3 dbg/an1209d/refit_same.py HOLDS.json [HOLDS2.json ...]
Pairs = (close-up of a real thief, reported man within the rule's reach) with the features the agent's _p_same uses.
Reports, per decision and first-order only (later decisions are not replayed): wrong holds (a new man put down as a
reported one) and wrong news (a reported man taken for new) under the shipped weights and under the refit."""
import json, math, sys
import numpy as np
WALK, ERR = 2.0, 4.0
W0 = (9.448, -5.478, -1.248, 0.482, -0.169, 1.204, 0.728, 3.985, -1.359, -0.141)
rows = [r for f in sys.argv[1:] for r in json.load(open(f))]


def feats(d, dist, dt, apart, runner):
    reach = (7.0 if runner else WALK) * dt + ERR
    sp = dist / (dt + 3.0)
    return [1.0, d, math.log1p(dist), math.log1p(dt), 0.0, 0.0, math.log1p(dist) - math.log1p(reach), float(apart), min(sp, 3.0), max(sp - 1.0, 0.0)]


dec = []
for r in rows:
    cs = [c for c in r["cands"] if c.get("d") is not None and c.get("p") is not None]
    if not cs or r["why"] in ("close look", "reopen look", "first", "no look"):
        continue
    dec.append((r["seed"], [(feats(c["d"], c["dist"], c["dt"], c["apart"], c["runner"]), int(c["same"]), c["p"]) for c in cs], r))
seeds = sorted({d[0] for d in dec})
print(f"decisions by the look rule: {len(dec)} from {len(seeds)} seeds; pairs {sum(len(d[1]) for d in dec)}, same {sum(c[1] for d in dec for c in d[1])}")


def fit(P, l2=0.3, keep=(0, 1, 2, 3, 6, 7, 8, 9)):
    X = np.array([p[0] for p in P])[:, keep]
    y = np.array([p[1] for p in P], dtype=float)
    w = np.zeros(X.shape[1])
    for _ in range(60):
        q = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (q - y) + l2 * w
        H = (X * (q * (1 - q))[:, None]).T @ X + l2 * np.eye(X.shape[1])
        w -= np.linalg.solve(H, g)
    full = np.zeros(10)
    full[list(keep)] = w
    return full


def score(decs, w, thr=0.5):
    wh = wn = 0
    for _s, cs, _r in decs:
        ps = [1 / (1 + math.exp(-max(-50, min(50, float(np.dot(w, c[0])))))) for c in cs]
        k = int(np.argmax(ps))
        any_same = any(c[1] for c in cs)
        if ps[k] > thr:
            wh += not cs[k][1]
        else:
            wn += any_same
    return wh, wn


print("shipped weights  : wrong holds %d, wrong news %d" % score(dec, np.array(W0)))
K = 5
rng = np.random.default_rng(7)
perm = rng.permutation(len(seeds))
fold = {seeds[i]: k % K for k, i in enumerate(perm)}
for l2 in (0.1, 1.0, 5.0):
    for thr in (0.5, 0.4, 0.3):
        tot = [0, 0]
        for k in range(K):
            tr = [c for d in dec if fold[d[0]] != k for c in d[1]]
            w = fit(tr, l2)
            a, b = score([d for d in dec if fold[d[0]] == k], w, thr)
            tot[0] += a; tot[1] += b
        print(f"refit l2 {l2:4.1f} thr {thr}: cross-validated wrong holds {tot[0]}, wrong news {tot[1]}")
w = fit([c for d in dec for c in d[1]], 1.0)
print("weights on all:", ",".join(f"{v:.3f}" for v in w))
