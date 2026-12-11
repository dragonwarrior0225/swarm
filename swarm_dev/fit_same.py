"""Fit the agent's same-man rule on the read analysis (analyze_reads.py output), development only.

Each pair is a confirmed close-up of a thief and one man the agent had already counted as reported, with the look
(re-id) distance between them, how far apart they were placed and how long since that man was last seen. The label
is whether they are the same thief. A logistic model of P(same) is fitted per pair by Newton's method; the agent then
holds a report when any reported man is the same at P > 0.5. Scored on held-out seeds against the rule the agent has
today (the 35 m gate, re-id only below SAME or above DIFF), counted per read: repeats let through and new men held.

  python fit_same.py READS.jsonl [READS2.jsonl ...]
"""
import json
import math
import sys

import numpy as np

rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]


def thr(r):
    return 0.7 if r["night"] else 0.6


def feats(o, night):
    d = o["reid"]
    dist = o["dist"]
    dt = o["dt"] if o["dt"] is not None else 60.0
    return [1.0, d, math.log1p(dist), math.log1p(dt), float(night), d * float(night), math.log1p(dist) - math.log1p(dt)]


pairs = []
for r in rows:
    if not isinstance(r["who"], int):
        continue
    for o in r["others"]:
        if o["reid"] is None or not isinstance(o["who"], int):
            continue
        pairs.append((r["seed"], feats(o, r["night"]), int(o["who"] == r["who"])))
seeds = sorted({p[0] for p in pairs})
print(f"{len(rows)} reads, {len(pairs)} pairs with a look on both sides from {len(seeds)} seeds, "
      f"same {sum(p[2] for p in pairs)}")


def fit(P, l2=1e-2):
    X = np.array([p[1] for p in P])
    y = np.array([p[2] for p in P], dtype=float)
    w = np.zeros(X.shape[1])
    for _ in range(50):
        z = X @ w
        q = 1 / (1 + np.exp(-z))
        g = X.T @ (q - y) + l2 * w
        H = (X * (q * (1 - q))[:, None]).T @ X + l2 * np.eye(X.shape[1])
        w -= np.linalg.solve(H, g)
    return w


def p_same(w, o, night):
    return 1 / (1 + math.exp(-float(np.dot(w, feats(o, night)))))


def today(r, o):
    """The agent's rule today for one reported man: same when the look says so, else within the gate unless the look
    clears him (the speed disc is left out)."""
    k = 0 if r["night"] else 1
    same_t = 0.34
    diff_t = 1.35 if r["night"] else 1.2
    if o["reid"] is not None and o["reid"] < same_t:
        return True
    if o["reid"] is not None and o["reid"] > diff_t:
        return False
    return o["dist"] < 35.0


def judge(rule, test_seeds):
    """Per read with a confirmed thief (p >= the agent's threshold): repeats let through, new men held, both right."""
    c = dict(repeat_through=0, repeat_held=0, new_reported=0, new_held=0)
    for r in rows:
        if r["seed"] not in test_seeds or not isinstance(r["who"], int) or r["p"] < thr(r) or not r["inside"]:
            continue
        others = [o for o in r["others"] if isinstance(o["who"], int) or o["who"] is None]
        same = any(rule(r, o) for o in r["others"])
        truth_repeat = any(o["who"] == r["who"] for o in r["others"])
        if truth_repeat:
            c["repeat_held" if same else "repeat_through"] += 1
        else:
            c["new_held" if same else "new_reported"] += 1
    return c


# leave-seeds-out: fit on 4/5 of the seeds, judge on the rest, five times
rng = np.random.default_rng(0)
order = rng.permutation(seeds)
folds = [set(order[i::5]) for i in range(5)]
tot_today, tot_fit = {}, {}
for f in folds:
    w = fit([p for p in pairs if p[0] not in f])

    def rule_fit(r, o, w=w):
        if o["reid"] is None:
            return today(r, o)
        return p_same(w, o, r["night"]) > 0.5

    for k, v in judge(today, f).items():
        tot_today[k] = tot_today.get(k, 0) + v
    for k, v in judge(rule_fit, f).items():
        tot_fit[k] = tot_fit.get(k, 0) + v
print("held-out reads   today's rule:", tot_today)
print("held-out reads   fitted rule: ", tot_fit)
w = fit(pairs)
names = ["bias", "reid", "log1p(dist)", "log1p(dt)", "night", "reid*night", "log1p(dist)-log1p(dt)"]
print("weights (all seeds):", {n: round(float(x), 3) for n, x in zip(names, w)})
json.dump(dict(names=names, w=[float(x) for x in w]), open("same_rule.json", "w"))
# the look distance at which P(same) = 0.5 for a few places and times, by day and by night
for night in (False, True):
    for dist, dt in ((5, 5), (15, 20), (35, 30), (60, 40), (100, 150)):
        lo, hi = 0.0, 4.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if p_same(w, dict(reid=mid, dist=dist, dt=dt), night) > 0.5:
                lo = mid
            else:
                hi = mid
        print(f"  {'night' if night else 'day  '} {dist:>4} m {dt:>4} s: same below look distance {lo:.2f}")
