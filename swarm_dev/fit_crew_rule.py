"""Fit the same-man rule with the crew evidence (most men seen at once vs men reported) on frames63.py logs.

  python fit_crew_rule.py DIR [DIR ...]          -> held-out comparison of encodings, weights of the best

Pairs: each confirmed close-up of a thief (p >= 0.45) against each man the agent had reported then (live position
and time since last seen, as the agent's rule reads them). Crew evidence k = the most men seen at once in one frame
so far (confident, >= 3 m apart, boxes >= 10 px apart), against r = men reported.
"""
import glob
import itertools
import json
import math
import sys

import numpy as np

S, D, GAP = 0.6, 3.0, 10.0


def gap(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def kcount(dets):
    ds = sorted([d for d in dets if d[0] >= S], key=lambda d: -d[0])
    ch = []
    for d in ds:
        if all(math.hypot(d[1] - c[1], d[2] - c[2]) >= D and gap(d[3], c[3]) >= GAP for c in ch):
            ch.append(d)
    return len(ch)


ENC = {
    "none": lambda k, r: [],
    "k > r": lambda k, r: [1.0 if k > r else 0.0],
    "clip(k - r)": lambda k, r: [float(max(-1, min(2, k - r)))],
    "k > r, k >= 2": lambda k, r: [1.0 if k > r else 0.0, 1.0 if k >= 2 else 0.0],
}

pairs = []
for d in sys.argv[1:]:
    for f in sorted(glob.glob(f"{d}/*.json")):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        ks, km = [], 0
        for fr in sorted(r["frames"], key=lambda x: x["n"]):
            km = max(km, kcount(fr["dets"]))
            ks.append((fr["n"], km))

        def k_at(n):
            k = 0
            for fn, kk in ks:
                if fn <= n:
                    k = kk
            return k

        for a in r["reads"]:
            if not isinstance(a["who"], int) or a["emb"] is None or not a["best_is_person"] or a["p"] < 0.45:
                continue
            k, nrep = k_at(a["n"]), len(a["reported"])
            for o in a["reported"]:
                if not isinstance(o.get("who"), int) or not o["embs"] or o["last_n"] < 0:
                    continue
                e = np.asarray(a["emb"], dtype=np.float32)
                dd = min(float(np.sum((e - np.asarray(x, dtype=np.float32)) ** 2)) for x in o["embs"])
                dist = math.hypot(a["xy"][0] - o["xy"][0], a["xy"][1] - o["xy"][1])
                dt = (a["n"] - o["last_n"]) / 10.0
                ld, lt = math.log1p(dist), math.log1p(max(0.0, dt))
                nt = float(r["night"])
                pairs.append((f"{d}/{r['seed']}", a["n"], [1.0, dd, ld, lt, nt, dd * nt, ld - lt], k, nrep,
                              int(o["who"] == a["who"])))
seeds = sorted({p[0] for p in pairs})
print(f"{len(pairs)} pairs from {len(seeds)} patrols, same {sum(p[5] for p in pairs)}")


def fit(X, y, l2=1e-2):
    w = np.zeros(X.shape[1])
    for _ in range(80):
        q = 1 / (1 + np.exp(-(X @ w)))
        w -= np.linalg.solve((X * (q * (1 - q))[:, None]).T @ X + l2 * np.eye(X.shape[1]), X.T @ (q - y) + l2 * w)
    return w


def X_of(P, enc):
    return np.array([p[2] + ENC[enc](p[3], p[4]) for p in P])


rng = np.random.default_rng(0)
order = rng.permutation(len(seeds))
folds = [set(seeds[i] for i in order[k::5]) for k in range(5)]
best = None
for enc in ENC:
    c = dict(repeat_through=0, repeat_held=0, new_reported=0, new_held=0)
    for fo in folds:
        tr = [p for p in pairs if p[0] not in fo]
        te = [p for p in pairs if p[0] in fo]
        w = fit(X_of(tr, enc), np.array([p[5] for p in tr], dtype=float))
        by = {}
        for p, x in zip(te, X_of(te, enc)):
            b = by.setdefault((p[0], p[1]), [False, False])
            b[0] |= float(np.dot(w, x)) > 0
            b[1] |= bool(p[5])
        for held, truth in by.values():
            c[("repeat_held" if held else "repeat_through") if truth else ("new_held" if held else "new_reported")] += 1
    err = c["repeat_through"] + c["new_held"]
    print(f"  {enc:14} held-out reads {c}  errors {err}")
    if best is None or err < best[1]:
        best = (enc, err)
enc = best[0]
w = fit(X_of(pairs, enc), np.array([p[5] for p in pairs], dtype=float))
print("best encoding:", enc, "weights (all patrols):", [round(float(x), 4) for x in w])
json.dump(dict(encoding=enc, w=[float(x) for x in w]), open("crew_rule.json", "w"))
