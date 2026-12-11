"""Oracle look at a 'census' rule on the logged stand-off flights: how many distinct inside thieves show as good figures in ONE thermal frame?
   python3 dbg/an1207/census.py"""
import json, collections
import numpy as np
J = json.load(open("/root/swarm_dev/dbg/an1207/rp_rows.json"))
R = np.load("/root/swarm_dev/dbg/an1207/rp_rows.json.rows.npy")
C = "fl t c s other h w r hm inb lo hi tid hits tall sum_p sum_d best near age rep why kind who inside iou entry out_n stage done edge crowd mixed cx cy hag rp rd cls iou_t n lo_prev".split()
ix = {k: i for i, k in enumerate(C)}
col = lambda k: R[:, ix[k]]
fl = col("fl").astype(int)
order = np.argsort(fl, kind="stable"); R = R[order]; fl = fl[order]
starts = np.searchsorted(fl, np.arange(len(J) + 1))
print("flights", len(J), "rows", len(R), "| replay verdicts: missed", sum(j["threats"] - len(set(j["valid"])) for j in J), "FA", sum(len(j["fa"]) for j in J))
for S, H in ((0.8, 20), (0.8, 14), (0.7, 12), (0.5, 8)):
    tot = collections.Counter(); best_hist = collections.Counter(); miss = 0; men = 0; fa_best = 0
    for f, j in enumerate(J):
        n = j["threats"]
        if n == 0:
            continue
        A = R[starts[f]:starts[f + 1]]
        good = (A[:, ix["s"]] >= S) & (A[:, ix["h"]] >= H)
        thief = good & (A[:, ix["kind"]] == 1) & (A[:, ix["inside"]] == 1) & (A[:, ix["iou"]] >= 0.5)
        best = 0
        if thief.any():
            t = A[thief, ix["t"]]; who = A[thief, ix["who"]]
            for tt in np.unique(t):
                best = max(best, len(set(who[t == tt])))
        ever = len(set(A[thief, ix["who"]])) if thief.any() else 0
        tot[n] += 1; best_hist[(n, best)] += 1; miss += n - best; men += n
        tot[("ever", n)] += ever
    print(f"gates score >= {S}, height >= {H} px: men {men} | best single frame holds all but {miss} men (oracle census bound, misses only)")
    for n in sorted(k for k in tot if isinstance(k, int)):
        print(f"   crew {n}: flights {tot[n]:4d} | best-frame count: " + " ".join(f"{b}:{best_hist[(n, b)]}" for b in range(n + 1)) + f" | men ever seen good {tot[('ever', n)]} of {n * tot[n]}")
