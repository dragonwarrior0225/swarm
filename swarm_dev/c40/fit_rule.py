"""Fit P(same man) on v40 close-ups: each confirmed sighting against every man in the ledger, with the truth.
  python c40/fit_rule.py DIR"""
import json, sys, glob, os, math, collections
import numpy as np
GS = 6.0
rows = [json.load(open(f)) for f in glob.glob(os.path.join(sys.argv[1], "*.json"))]
X, Y, G = [], [], []
for r in rows:
    men = []            # truth of each man, in order of creation (report reads)
    for x in r["reads"]:
        if x.get("cands") is not None and isinstance(x["true"], int):
            for (k, d, dist, dt, rdist, rdt, runner, excl) in x["cands"]:
                if k >= len(men) or d is None or not isinstance(men[k], int) or excl:
                    continue
                X.append((d, dist, dt, rdist, rdt, float(r["night"]), float(runner)))
                Y.append(int(men[k] == x["true"]))
                G.append(r["seed"])
        if x.get("report"):
            men.append(x["true"])
X, Y = np.array(X, dtype=float), np.array(Y)
print(len(rows), "seeds,", len(Y), "pairs,", Y.sum(), "same")
def feats(X):
    d, dist, dt, night = X[:, 0], X[:, 1], X[:, 2], X[:, 5]
    reach = 2.0 * dt + 4.0
    return np.column_stack([np.ones(len(X)), d, np.log1p(dist), np.log1p(dt), night, d * night,
                            np.log1p(dist) - np.log1p(reach)])
def fit(F, Y, l2=1e-2, iters=200):
    w = np.zeros(F.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - Y) + l2 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + l2 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w
F = feats(X)
inreach = X[:, 1] <= 2.0 * X[:, 2] + 4.0
print("in reach:", inreach.sum(), "same", Y[inreach].sum(), "| out of reach same (hard gate errors):", Y[~inreach].sum(), "of", (~inreach).sum())
# 5-fold by seed on in-reach pairs
seeds = np.array(G); us = np.unique(seeds); rng = np.random.default_rng(0); rng.shuffle(us)
fold = {s: i % 5 for i, s in enumerate(us)}
fo = np.array([fold[s] for s in seeds])
m = inreach
for name, cols in (("d only", [0, 1, 4, 5]), ("full", list(range(F.shape[1])))):
    err = collections.Counter()
    for k in range(5):
        tr, te = m & (fo != k), m & (fo == k)
        w = fit(F[tr][:, cols], Y[tr])
        p = 1 / (1 + np.exp(-F[te][:, cols] @ w))
        err["same->new"] += int(((p <= 0.5) & (Y[te] == 1)).sum()); err["diff->same"] += int(((p > 0.5) & (Y[te] == 0)).sum())
    print(f"  {name:7s} held-out errors: same judged new {err['same->new']}, other judged same {err['diff->same']}")
w = fit(F[m], Y[m])
print("weights (1, d, log1p(dist), log1p(dt), night, d*night, log1p(dist)-log1p(reach)):", np.round(w, 3).tolist())
# current provisional rule (tau 0.65 day / 0.70 night)
tau = np.where(X[:, 5] > 0, 0.70, 0.65)
p0 = 1 / (1 + np.exp(-8 * (tau - X[:, 0])))
print("  provisional rule errors: same judged new", int(((p0 <= 0.5) & (Y == 1) & m).sum()), " other judged same", int(((p0 > 0.5) & (Y == 0) & m).sum()))

# ---- per-sighting decisions, 5-fold by seed: each confirmed sighting with a ledger, decided as the agent would
reads = []   # (seed, night, truth_is_known_man, cand features list)
for r in rows:
    men = []
    for x in r["reads"]:
        if x.get("cands") is not None and isinstance(x["true"], int) and x["cands"]:
            known = x["true"] in [m for m in men if isinstance(m, int)]
            cs = []
            for (k, d, dist, dt, rdist, rdt, runner, excl) in x["cands"]:
                if excl or d is None or k >= len(men):
                    continue
                if dist > 2.0 * dt + 4.0 + GS:
                    continue
                cs.append((d, dist, dt, rdist, rdt, float(r["night"]), float(runner)))
            reads.append((r["seed"], r["night"], known, cs))
        if x.get("report"):
            men.append(x["true"])
print(len(reads), "confirmed sightings with a ledger;", sum(k for _, _, k, _ in reads), "of a man already reported")
def decide(cs, w, cols, thr=0.5):
    if not cs: return False
    F = feats(np.array(cs, dtype=float))[:, cols]
    return bool((1 / (1 + np.exp(-F @ w))).max() > thr)
for name, cols in (("d only", [0, 1, 4, 5]), ("full", list(range(7)))):
    for thr in (0.35, 0.5, 0.65):
        rep = held = 0
        for k in range(5):
            tr = m & (fo != k)
            w = fit(F[tr][:, cols], Y[tr])
            for seed, night, known, cs in reads:
                if fold[seed] != k: continue
                same = decide(cs, w, cols, thr)
                rep += int(known and not same); held += int(same and not known)
        print(f"  {name:7s} thr {thr}: repeats {rep}, new men held {held}, total {rep + held}")
tau_rep = sum(1 for s, n, known, cs in reads if known and not any(1 / (1 + np.exp(-8 * ((0.70 if c[5] else 0.65) - c[0]))) > 0.5 for c in cs))
tau_held = sum(1 for s, n, known, cs in reads if (not known) and any(1 / (1 + np.exp(-8 * ((0.70 if c[5] else 0.65) - c[0]))) > 0.5 for c in cs))
print(f"  provisional rule: repeats {tau_rep}, new men held {tau_held}")
