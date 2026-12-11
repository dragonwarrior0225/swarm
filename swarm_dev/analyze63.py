"""Analyse an agent's logged close-up decisions (collect63.py output), development only.

  python analyze63.py DIR [DIR ...]

1. Same-man rule refit on the agent's own pairs: each confirmed close-up of a thief inside against every man the agent
   had reported at that moment; features from the live track (position now, time since last seen) or from the report
   (position and time of the report). Judged per read on held-out seeds: repeats let through, new men held.
2. Fence: the signed fence distance of confirmed close-ups of men inside vs outside, per margin.
3. Close-up score bands: new men, repeats and anything else, by day and night.
"""
import glob
import json
import math
import sys

import numpy as np

rows = []
for d in sys.argv[1:]:
    for f in sorted(glob.glob(f"{d}/*.json")):
        try:
            rows.append(json.load(open(f)))
        except Exception:
            pass
print(f"{len(rows)} seeds, {sum(len(r['reads']) for r in rows)} reads, threats {sum(r['threats'] for r in rows)}, "
      f"mistakes {sum(r['missed'] + r['fa'] for r in rows)}")


def feats(d, dist, dt, night):
    ld, lt = math.log1p(dist), math.log1p(max(0.0, dt))
    return [1.0, d, ld, lt, float(night), d * float(night), ld - lt]


def look(e, embs):
    if e is None or not embs:
        return None
    e = np.asarray(e, dtype=np.float32)
    return min(float(np.sum((e - np.asarray(x, dtype=np.float32)) ** 2)) for x in embs)


def pairs(kind):
    out = []
    for r in rows:
        night = r["night"]
        for a in r["reads"]:
            if not isinstance(a["who"], int) or a["emb"] is None or not a["best_is_person"] or a["p"] < 0.45:
                continue
            for o in a["reported"]:
                if not isinstance(o.get("who"), int):
                    continue
                d = look(a["emb"], o["embs"])
                if d is None:
                    continue
                if kind == "live":
                    dist = math.hypot(a["xy"][0] - o["xy"][0], a["xy"][1] - o["xy"][1])
                    dt = (a["n"] - o["last_n"]) / 10.0 if o["last_n"] >= 0 else 60.0
                else:
                    rx = o["rep_xy"] or o["xy"]
                    dist = math.hypot(a["xy"][0] - rx[0], a["xy"][1] - rx[1])
                    dt = (a["n"] - o["rep_n"]) / 10.0 if o["rep_n"] >= 0 else 60.0
                out.append((r["seed"], feats(d, dist, dt, night), int(o["who"] == a["who"]), a))
    return out


def fit(P, l2=1e-2):
    X = np.array([p[1] for p in P]); y = np.array([p[2] for p in P], dtype=float)
    w = np.zeros(X.shape[1])
    for _ in range(60):
        q = 1 / (1 + np.exp(-(X @ w)))
        w -= np.linalg.solve((X * (q * (1 - q))[:, None]).T @ X + l2 * np.eye(X.shape[1]), X.T @ (q - y) + l2 * w)
    return w


def judge(P, w):
    """Per read (a thief inside, p >= 0.45): held when any reported man is the same at P > 0.5."""
    by = {}
    for seed, x, y, a in P:
        k = (seed, a["n"])
        z = float(np.dot(w, x))
        same = z > 0
        cur = by.setdefault(k, [False, False])
        cur[0] |= same
        cur[1] |= bool(y)
    c = dict(repeat_through=0, repeat_held=0, new_reported=0, new_held=0)
    for held, truth_same in by.values():
        if truth_same:
            c["repeat_held" if held else "repeat_through"] += 1
        else:
            c["new_held" if held else "new_reported"] += 1
    return c


for kind in ("report", "live"):
    P = pairs(kind)
    seeds = sorted({p[0] for p in P})
    rng = np.random.default_rng(0)
    order = rng.permutation(len(seeds))
    folds = [set(seeds[i] for i in order[k::5]) for k in range(5)]
    tot = {}
    for f in folds:
        w = fit([p for p in P if p[0] not in f])
        for k2, v in judge([p for p in P if p[0] in f], w).items():
            tot[k2] = tot.get(k2, 0) + v
    w = fit(P)
    print(f"\nrule on {kind} features: {len(P)} pairs, same {sum(p[2] for p in P)}; held-out per read {tot}")
    print("   weights", [round(float(x), 3) for x in w])

# today's decisions per read, for comparison (the agent's own rule)
c = dict(repeat_through=0, repeat_held=0, new_reported=0, new_held=0)
for r in rows:
    for a in r["reads"]:
        if not isinstance(a["who"], int) or not a["inside"] or not a["best_is_person"] or a["p"] < 0.6:
            continue
        truth_same = any(o.get("who") == a["who"] for o in a["reported"])
        if not (a["report"] or a["held"]):
            continue
        if truth_same:
            c["repeat_through" if a["report"] else "repeat_held"] += 1
        else:
            c["new_reported" if a["report"] else "new_held"] += 1
print("\nthe agent's own decisions (reads it reported or held):", c)

# fence
conf = [(a, r["night"]) for r in rows for a in r["reads"] if isinstance(a["who"], int) and a["best_is_person"]
        and a["p"] >= 0.6 and a["fence_m"] is not None]
print(f"\nfence: {len(conf)} confirmed close-ups of thieves; inside {sum(a['inside'] for a, _ in conf)}")
for m in (-1.0, 0.0, 0.5, 1.0, 1.5, 2.0):
    defer_in = sum(1 for a, _ in conf if a["inside"] and a["fence_m"] < m)
    stop_out = sum(1 for a, _ in conf if not a["inside"] and a["fence_m"] < m)
    pass_out = sum(1 for a, _ in conf if not a["inside"] and a["fence_m"] >= m)
    print(f"   report from {m:+.1f} m: defers {defer_in} close-ups of men inside, stops {stop_out}, lets {pass_out} of men outside through")
err = [math.hypot(a["xy"][0] - a["true_xy"][0], a["xy"][1] - a["true_xy"][1]) for a, _ in conf if a["true_xy"]]
if err:
    err.sort()
    print("   track position error at the close-up: p50 %.2f p80 %.2f p90 %.2f p95 %.2f" % tuple(err[int(q * len(err)) - 1] for q in (0.5, 0.8, 0.9, 0.95)))

# score bands
for night in (False, True):
    print(f"\n{'night' if night else 'day'} close-up score bands (best is a person):")
    for lo, hi in ((0.45, 0.5), (0.5, 0.55), (0.55, 0.6), (0.6, 0.65), (0.65, 0.7), (0.7, 1.01)):
        sel = [a for r in rows if r["night"] == night for a in r["reads"] if a["best_is_person"] and lo <= a["p"] < hi]
        new = sum(1 for a in sel if isinstance(a["who"], int) and a["inside"] and not any(o.get("who") == a["who"] for o in a["reported"]))
        rep = sum(1 for a in sel if isinstance(a["who"], int) and any(o.get("who") == a["who"] for o in a["reported"]))
        bad = sum(1 for a in sel if not isinstance(a["who"], int))
        out = sum(1 for a in sel if isinstance(a["who"], int) and not a["inside"])
        print(f"   {lo:.2f}-{hi:.2f}: new man inside {new:3d}  repeat {rep:3d}  outside {out:2d}  no thief {bad:2d}")
