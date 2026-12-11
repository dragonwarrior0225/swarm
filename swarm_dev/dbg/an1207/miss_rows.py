"""For each man still missed under the v221 rules: what blocked his clean frames (score >= 0.8, inside, box overlap >= 0.5)?"""
import json, collections
import numpy as np
import sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "/root/swarm_dev/dbg/an1207/rp_rows.json"
J = json.load(open(SRC))
R = np.load(SRC + ".rows.npy")
story = {(r["d"], r["fl"], r["k"]): r for r in json.load(open("/root/swarm_dev/dbg/an1207/miss_story.json"))}
C = "fl t c s other h w r hm inb lo hi tid hits tall sum_p sum_d best near age rep why kind who inside iou entry out_n stage done edge crowd mixed cx cy hag rp rd cls iou_t n lo_prev".split()
ix = {k: i for i, k in enumerate(C)}
WHYS = ["None", "score", "small", "edge", "hits", "dog", "short", "big", "fence", "dock", "height", "crowded", "mixed", "held", "wait"]
fl = R[:, 0].astype(int); order = np.argsort(fl, kind="stable"); R = R[order]; fl = fl[order]
starts = np.searchsorted(fl, np.arange(len(J) + 1))
tot = collections.Counter(); role_tot = collections.defaultdict(collections.Counter); nclean = []
for f, j in enumerate(J):
    n = j["threats"]; got = set(j["valid"])
    if n < 2: continue
    A = R[starts[f]:starts[f + 1]]
    for k in range(n):
        if k in got: continue
        st = story[(j["d"], j["seed"], k)]
        role = "lookout" if "lookout" in st["stages"] else ("cutter" if "out:cutting the fence" in st["stages"] else "worker")
        m = (A[:, ix["kind"]] == 1) & (A[:, ix["who"]] == k) & (A[:, ix["inside"]] == 1) & (A[:, ix["iou"]] >= 0.5) & (A[:, ix["s"]] >= 0.8)
        B = A[m]
        nclean.append(len(B))
        if not len(B):
            tot["no clean frame"] += 1; role_tot[role]["no clean frame"] += 1; continue
        # the most 'reportable' clean frame: prefer frames with why None/held/wait, then others
        c = collections.Counter()
        for b in B:
            c[("on a reported track" if b[ix["rep"]] > 0 else "free track", WHYS[int(b[ix["why"]])])] += 1
        # binding blocker = the least severe one he ever had
        rank = ["None", "wait", "held", "mixed", "crowded", "hits", "short", "small", "edge", "fence", "height", "big", "dog", "dock", "score"]
        free = [w for (tr, w), v in c.items() if tr == "free track"]
        if free:
            best = min(free, key=rank.index); key = "free track: " + best
        else:
            key = "only ever on a reported man's track"
        tot[key] += 1; role_tot[role][key] += 1
        tot["_frames on a reported track"] += sum(v for (tr, w), v in c.items() if tr != "free track"); tot["_frames clean"] += len(B)
print("missed men of crews of 2+:", len(nclean), "| clean frames per missed man: median", int(np.median(nclean)), "| share of their clean frames spent on a reported man's track:",
      round(tot["_frames on a reported track"] / max(1, tot["_frames clean"]), 2))
for k, v in sorted(tot.items(), key=lambda kv: -kv[1]):
    if not k.startswith("_"): print(f"   {k:44s} {v:3d}")
for role, c in role_tot.items():
    print(role, dict(sorted(c.items(), key=lambda kv: -kv[1])))
