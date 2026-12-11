"""Refit P(same man) with how many men the ledger holds at the decision (v76 logs). 5-fold CV by seed; per-sighting
cost = repeats + HOLD_W * holds. Feature sets: 'deq' (as v76's rule), 'men' (+ log number of men, one-man flag),
'men2' (+ that, the candidate's rank by look among the men, and the gap to the next best look).
  python c40/fit_rule7.py DIR [DIR...]"""
import json, sys, glob, os
import numpy as np
HOLD_W = 0.8
OLD_W = np.array([9.448, -5.478, -1.248, 0.482, -0.169, 1.204, 0.728, 3.985, -1.359, -0.141])
rows = [json.load(open(f)) for d in sys.argv[1:] for f in glob.glob(os.path.join(d, "*.json"))]
X, Y, G, reads = [], [], [], []
for r in rows:
    men = []
    for x in r["reads"]:
        if x.get("cands") and isinstance(x["true"], int) and x.get("why") in ("look", "unsure", "close look", "out of reach"):
            known = x["true"] in [m for m in men if isinstance(m, int)]
            cs, idx = [], []
            valid = [c for c in x["cands"] if len(c) >= 15 and c[11] is not None and c[14] is not None and c[0] < len(men)]
            ds = sorted(c[11] for c in valid)
            for c in valid:
                second = [v for v in ds if v != c[11]]
                gap = (min(second) - c[11]) if second else 1.0
                feat = (c[11], c[13], c[14], c[2], c[3], float(r["night"]), float(c[6]), float(c[7]),
                        float(len(men)), float(sum(1 for v in ds if v < c[11])), gap)
                cs.append(feat)
                if isinstance(men[c[0]], int):
                    X.append(feat); Y.append(int(men[c[0]] == x["true"])); G.append(r["seed"])
            reads.append((r["seed"], known, cs, x.get("why")))
        if x.get("report"):
            men.append(x["true"])
X, Y = np.array(X, dtype=float), np.array(Y)
print(len(rows), "seeds,", len(Y), "pairs,", int(Y.sum()), "same;", len(reads), "sightings,", sum(k for _, k, _, _ in reads), "known")


def feats(X, fs):
    deq, dl, mis, dist, dt, night, runner, apart, nmen, rank, gap = X.T
    reach = np.where(runner > 0, 7.0, 2.0) * dt + 4.0
    cols = [np.ones(len(X)), deq, np.log1p(dist), np.log1p(dt), night, deq * night, np.log1p(dist) - np.log1p(reach), apart]
    sp = dist / (dt + 3.0)
    cols += [np.minimum(sp, 3.0), np.maximum(sp - 1.0, 0.0)]
    if fs in ("men", "men2"):
        cols += [np.log(np.maximum(nmen, 1)), (nmen == 1).astype(float)]
    if fs == "men2":
        cols += [(rank > 0).astype(float), np.clip(gap, -1, 1)]
    return np.column_stack(cols)


def fit(F, Y, l2=1e-2):
    w = np.zeros(F.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-F @ w)); g = F.T @ (p - Y) + l2 * w
        H = (F * (p * (1 - p))[:, None]).T @ F + l2 * np.eye(len(w)); w -= np.linalg.solve(H, g)
    return w


us = np.unique(G); rng = np.random.default_rng(0); rng.shuffle(us); fold = {s: i % 5 for i, s in enumerate(us)}
fo = np.array([fold[s] for s in G])


def cost(pfun, thr):
    rep = held = 0
    for seed, known, cs, _ in reads:
        if seed not in fold or not cs:
            continue
        same = bool(pfun(seed, np.array(cs, dtype=float)).max() > thr)
        rep += int(known and not same); held += int(same and not known)
    return rep, held


old = lambda seed, C: 1 / (1 + np.exp(-feats(C, "deq") @ OLD_W))
for thr in (0.4, 0.5):
    rep, held = cost(old, thr)
    print(f"as run thr {thr}: repeats {rep}, held {held}, cost {rep + HOLD_W * held:.1f}")
for fs in ("deq", "men", "men2"):
    ws = {k: fit(feats(X[fo != k], fs), Y[fo != k]) for k in range(5)}
    pf = lambda seed, C, fs=fs, ws=ws: 1 / (1 + np.exp(-feats(C, fs) @ ws[fold[seed]]))
    for thr in (0.3, 0.4, 0.5, 0.6):
        rep, held = cost(pf, thr)
        print(f"refit '{fs}' thr {thr}: repeats {rep}, held {held}, cost {rep + HOLD_W * held:.1f}")
    print("   weights:", ",".join(f"{v:.3f}" for v in fit(feats(X, fs), Y)))
