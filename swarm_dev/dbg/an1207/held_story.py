"""Missed men whose binding blocker is 'held' (v223 rules): what stood in the same frames?   python3 dbg/an1207/held_story.py"""
import json, collections, sys
import numpy as np
SRC = "/root/swarm_dev/dbg/an1207/rp_rows_nw2.json"
J = json.load(open(SRC)); R = np.load(SRC + ".rows.npy")
C = "fl t c s other h w r hm inb lo hi tid hits tall sum_p sum_d best near age rep why kind who inside iou entry out_n stage done edge crowd mixed cx cy hag rp rd cls iou_t n lo_prev".split()
ix = {k: i for i, k in enumerate(C)}
WHYS = ["None", "score", "small", "edge", "hits", "dog", "short", "big", "fence", "dock", "height", "crowded", "mixed", "held", "wait"]
fl = R[:, 0].astype(int); order = np.argsort(fl, kind="stable"); R = R[order]; fl = fl[order]
starts = np.searchsorted(fl, np.arange(len(J) + 1))
story = {(r["d"], r["fl"], r["k"]): r for r in json.load(open("/root/swarm_dev/dbg/an1207/miss_story.json"))}
tot = collections.Counter(); lines = []
for f, j in enumerate(J):
    n = j["threats"]; got = set(j["valid"])
    if n < 2: continue
    A = R[starts[f]:starts[f + 1]]
    rep_t = {}
    for v in j["verdicts"]:
        if v["verdict"] == "valid" and v.get("who") is not None:
            rep_t.setdefault(v["who"], v["t"])
    for k in range(n):
        if k in got: continue
        m = (A[:, ix["kind"]] == 1) & (A[:, ix["who"]] == k) & (A[:, ix["inside"]] == 1) & (A[:, ix["iou"]] >= 0.5) & (A[:, ix["s"]] >= 0.8) & (A[:, ix["rep"]] <= 0) & (A[:, ix["c"]] == 0)
        B = A[m]
        c = collections.Counter(WHYS[int(b[ix["why"]])] for b in B)
        rank = ["None", "wait", "held", "mixed", "crowded", "hits", "short", "small", "edge", "fence", "height", "big", "dog", "dock", "score"]
        if not c or min(c, key=rank.index) != "held":
            continue
        H = B[B[:, ix["why"]] == 13]
        # in each held frame: figures of already reported men in the same frame (truth), and how their tracks are flagged
        co_known = co_again = co_free = alone = 0
        for b in H:
            t = b[ix["t"]]
            same = A[(A[:, ix["t"]] == t) & (A[:, ix["kind"]] == 1) & (A[:, ix["who"]] != k)]
            reps = [x for x in same if rep_t.get(int(x[ix["who"]]), 1e9) < t and max(x[ix["s"]], x[ix["other"]]) >= 0.4]
            if not reps:
                alone += 1
            elif any(x[ix["rep"]] > 0 for x in reps):
                co_known += 1
            else:
                co_free += 1
        st = story[(j["d"], j["seed"], k)]
        role = "lookout" if "lookout" in st["stages"] else ("cutter" if "out:cutting the fence" in st["stages"] else "worker")
        nrep_before = sum(1 for w, tt in rep_t.items() if tt < H[0, ix["t"]])
        lines.append((j["d"], j["seed"][:12], j["cls"], n, k, role, len(H), f"{H[0, ix['t']]:.0f}-{H[-1, ix['t']]:.0f}s", "reported before", nrep_before,
                      "| held frames: no reported man in frame", alone, "reported man in frame on a reported track", co_known, "on a free track", co_free,
                      "| h px", int(np.median(H[:, ix["h"]])), "inb", round(float(np.median(H[:, ix["inb"]])), 1), "entry", int(H[:, ix["entry"]].max()), "out_n", int(H[:, ix["out_n"]].max())))
        tot["men"] += 1; tot["frames"] += len(H); tot["alone"] += alone; tot["co_known"] += co_known; tot["co_free"] += co_free
for l in lines: print(*l)
print(dict(tot))
