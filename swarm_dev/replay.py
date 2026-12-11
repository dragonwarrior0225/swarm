"""Replay report policies on the agent's recorded close-ups and count mistakes per seed (development only).

Input: a reads_dump.py file (every close-up the agent read in the collect62 patrols, scored by a zoom and a look
network, with the truth). Each seed's reads are replayed in time order through a policy that mirrors the agent's
close-up decision: person score threshold (day / night), two-look fusion, fence deferral, the same-man rule against
the men the policy itself has reported, and whether a track is dropped once judged the same man. A report is valid
for a new thief inside the fence, else a false alarm (repeat, not_threat, no_object). Mistakes = misses + false
alarms, the count the cross-seed x5 rule punishes. Men the agent never zoomed are misses under every policy (a fixed
floor here; only flight and zoom choices change it).

The same-man rule (logistic on look distance, placed distance and time) is fitted on identity pairs from the training
seeds: each confirmed close-up of a thief against every earlier confirmed track of the seed.
"""
import math
import pickle
import random
import sys

import numpy as np

SPLIT_VAL = None


def load(path):
    seeds = pickle.load(open(path, "rb"))
    for s in seeds:
        s["reads"].sort(key=lambda r: r["n"])
    return seeds


def is_val(seed):
    return seed["ds"] == "c62_val"


# ---------------------------------------------------------------------------------------------- look distances

def look_d(e, embs, agg):
    if e is None or not embs:
        return None
    ds = [float(np.sum((e.astype(np.float32) - x.astype(np.float32)) ** 2)) for x in embs]
    if agg == "min":
        return min(ds)
    if agg == "mean":
        return float(np.mean(ds))
    if agg == "med":
        return float(np.median(ds))
    raise ValueError(agg)


def feats(d, dist, dt, night):
    ld, lt = math.log1p(dist), math.log1p(max(0.0, dt))
    return [1.0, d, ld, lt, float(night), d * float(night), ld - lt]


# ---------------------------------------------------------------------------------------------- policy replay

DEFAULT = dict(thr_day=0.6, thr_night=0.6, fuse=True, fuse_each=0.45, fuse_mean=(0.62, 0.55), fuse_apart=20,
               fuse_inside=1.5, dog_veto=0.5, fence_in=1.0, rule="logit", w=None, theta=0.5, theta_night=None, band=None, crew_oracle=None, crew_lean=0.8, gate_m=35.0,
               agg_reported="min", agg_new="last", stop_after_same=True, max_zooms=4, defer_extra=3)


def replay_seed(seed, P):
    tracks = {}
    reported = []          # dict(track, xy, n, embs, who)
    found, fa = set(), dict(repeat=0, not_threat=0, no_object=0)
    night = seed["night"]
    thr = P["thr_night"] if night else P["thr_day"]
    for r in seed["reads"]:
        T = tracks.setdefault(r["track"], dict(hist=[], embs=[], zooms=0, deferred=0, same=False, never=False))
        if any(x["track"] == r["track"] for x in reported) or T["never"]:
            continue
        if P["stop_after_same"] and T["same"]:
            continue
        cap = P["max_zooms"] + (P["defer_extra"] if T["deferred"] else 0)
        if T["zooms"] >= cap:
            continue
        T["zooms"] += 1
        p = r["p"]
        T["hist"].append((r["n"], p, r["dog"]))
        e = r["emb"]
        if e is not None and p >= P["fuse_each"]:
            T["embs"].append(e)
        ok = r["best_is_person"] and p >= thr
        fence = r["fence_m"] if r["fence_m"] is not None else 99.0
        if not ok and P["fuse"] and r["best_is_person"] and p >= P["fuse_each"]:
            deep = fence >= P["fuse_inside"]
            earlier = [h for h in T["hist"][:-1] if r["n"] - h[0] >= P["fuse_apart"] and h[1] >= P["fuse_each"]]
            clean = all(h[2] < P["dog_veto"] for h in T["hist"])
            if deep and clean and earlier:
                if 0.5 * (p + max(h[1] for h in earlier)) >= P["fuse_mean"][1 if night else 0]:
                    ok = True
        if not ok:
            if not r["best_is_person"] and r["dog"] >= 0.6:
                T["never"] = True
            continue
        if fence < P["fence_in"]:
            T["deferred"] += 1
            continue
        # the same-man decision against the men this policy reported
        new_e = e if P["agg_new"] == "last" else None
        same = None
        best_ps = P["theta_night"] if (night and P.get("theta_night") is not None) else P["theta"]
        k = seed.get("crew_est", seed["threats"]) if P.get("crew_oracle") else None
        if k is not None:
            if len(reported) >= k:
                if reported:
                    T["same"] = True
                    continue                      # as many men reported as there are: hold
            elif P["crew_oracle"] == "lean" and reported:
                best_ps = P["crew_lean"]          # a man still unreported: hold only when surely the same
        for R in reported:
            dist = math.hypot(r["xy"][0] - R["xy"][0], r["xy"][1] - R["xy"][1])
            dt = (r["n"] - R["n"]) / 10.0
            if P["agg_new"] == "last":
                d = look_d(new_e, R["embs"], P["agg_reported"])
            else:
                ds = [look_d(x, R["embs"], P["agg_reported"]) for x in T["embs"]]
                ds = [x for x in ds if x is not None]
                d = (min(ds) if P["agg_new"] == "min" else float(np.mean(ds))) if ds else None
            if d is None:
                if dist < P["gate_m"]:
                    same = R
                    break
                continue
            z = float(np.dot(P["w"], feats(d, dist, dt, night)))
            ps = 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z))))
            if ps > best_ps:
                best_ps, same = ps, R
        # an unsure call waits for another look at this track, judged then on every look of it so far
        if P.get("band") is not None and reported:
            lo, hi = P["band"]
            pmax = 0.0
            for R in reported:
                if not R["embs"] or not T["embs"]:
                    continue
                dist = math.hypot(r["xy"][0] - R["xy"][0], r["xy"][1] - R["xy"][1])
                dt = (r["n"] - R["n"]) / 10.0
                ds = [look_d(x, R["embs"], P["agg_reported"]) for x in T["embs"]]
                d = float(np.mean([x for x in ds if x is not None])) if any(x is not None for x in ds) else None
                if d is None:
                    continue
                z = float(np.dot(P["w"], feats(d, dist, dt, night)))
                pmax = max(pmax, 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z)))))
            looks = len(T["embs"])
            if lo < pmax < hi and looks < P.get("band_looks", 3):
                T["pending"] = True
                continue
            same = None if pmax <= (P["theta_night"] if (night and P.get("theta_night") is not None) else P["theta"]) else same
            if pmax > (P["theta_night"] if (night and P.get("theta_night") is not None) else P["theta"]) and same is None:
                same = reported[0]
        if same is not None:
            T["same"] = bool(same["embs"]) or not P["stop_after_same"]
            continue
        # report
        who = r["who"]
        if isinstance(who, int):
            if not r["inside"]:
                fa["not_threat"] += 1
            elif who in found:
                fa["repeat"] += 1
            else:
                found.add(who)
        else:
            fa["no_object"] += 1
        reported.append(dict(track=r["track"], xy=r["xy"], n=r["n"], embs=list(T["embs"]), who=who))
    misses = seed["threats"] - len(found)
    return dict(found=len(found), misses=misses, **fa, mistakes=misses + sum(fa.values()))


def replay(seeds, P):
    tot = dict(seeds=0, threats=0, found=0, misses=0, repeat=0, not_threat=0, no_object=0, mistakes=0)
    for s in seeds:
        o = replay_seed(s, P)
        tot["seeds"] += 1
        tot["threats"] += s["threats"]
        for k in ("found", "misses", "repeat", "not_threat", "no_object", "mistakes"):
            tot[k] += o[k]
    return tot


# ---------------------------------------------------------------------------------------------- fitting the rule

def pairs_of(seeds, P, agg="min"):
    """Identity pairs: each confirmed close-up of a thief inside against every earlier confirmed track of the seed
    (its looks so far, its last placed position and time)."""
    out = []
    for s in seeds:
        night = s["night"]
        thr = P["thr_night"] if night else P["thr_day"]
        tracks = {}
        for r in s["reads"]:
            conf = r["best_is_person"] and r["p"] >= thr and isinstance(r["who"], int)
            if conf and r["emb"] is not None:
                for tid, U in tracks.items():
                    if tid == r["track"] or not U["embs"]:
                        continue
                    d = look_d(r["emb"], U["embs"], agg)
                    dist = math.hypot(r["xy"][0] - U["xy"][0], r["xy"][1] - U["xy"][1])
                    dt = (r["n"] - U["n"]) / 10.0
                    out.append((s["seed"], feats(d, dist, dt, night), int(U["who"] == r["who"])))
            if conf and r["emb"] is not None:
                U = tracks.setdefault(r["track"], dict(embs=[], who=r["who"]))
                U["embs"].append(r["emb"])
                U["xy"], U["n"], U["who"] = r["xy"], r["n"], r["who"]
    return out


def fit(pairs, l2=1e-2, weight_same=1.0):
    X = np.array([p[1] for p in pairs])
    y = np.array([p[2] for p in pairs], dtype=float)
    sw = np.where(y > 0, weight_same, 1.0)
    w = np.zeros(X.shape[1])
    for _ in range(60):
        q = 1 / (1 + np.exp(-(X @ w)))
        g = X.T @ (sw * (q - y)) + l2 * w
        H = (X * (sw * q * (1 - q))[:, None]).T @ X + l2 * np.eye(X.shape[1])
        w -= np.linalg.solve(H, g)
    return w


def show(name, t):
    print(f"  {name:44} mistakes {t['mistakes']:4d} ({t['mistakes'] / t['seeds']:.3f}/seed)  misses {t['misses']:3d}"
          f"  repeat {t['repeat']:3d}  not_threat {t['not_threat']:2d}  no_object {t['no_object']:2d}"
          f"  found {t['found']}/{t['threats']}")


if __name__ == "__main__":
    seeds = load(sys.argv[1])
    tr = [s for s in seeds if not is_val(s)]
    va = [s for s in seeds if is_val(s)]
    P = dict(DEFAULT)
    w = fit(pairs_of(tr, P))
    P["w"] = w
    print(f"train {len(tr)} seeds, val {len(va)} seeds; rule weights {np.round(w, 3).tolist()}")
    for name, ss in (("train", tr), ("val", va)):
        show(f"{name}: v20-like policy", replay(ss, P))
