"""Missed men of the fresh v223 flights (replay rp_k223.json + rows): blocker, best detector score, box height, crew size, light.
   python3 dbg/an1207/miss_k223.py"""
import json, collections
import numpy as np
J = json.load(open("/root/swarm_dev/dbg/an1207/rp_k223.json"))
R = np.load("/root/swarm_dev/dbg/an1207/rp_k223.json.rows.npy")
C = "fl t c s other h w r hm inb lo hi tid hits tall sum_p sum_d best near age rep why kind who inside iou entry out_n stage done edge crowd mixed cx cy hag rp rd cls iou_t n lo_prev".split()
ix = {k: i for i, k in enumerate(C)}
out = []
for f, j in enumerate(J):
    if j["threats"] == 0:
        continue
    A = R[R[:, 0] == f]
    for k in range(j["threats"]):
        if k in j["valid"]:
            continue
        w = j["whys"].get(str(k)) or {}
        big = {a: b for a, b in w.items() if a != "not detected"}
        main = (max(big, key=big.get) if sum(big.values()) >= 4 else "seen but not detected") if w else "never in frame"
        m = A[(A[:, ix["kind"]] == 1) & (A[:, ix["who"]] == k) & (A[:, ix["inside"]] == 1)]
        s = m[:, ix["s"]] if len(m) else np.zeros(0)
        out.append(dict(seed=j["seed"][:10], cls=j["cls"], n=j["threats"], k=k, main=main, frames=int(len(m)), nd=int(w.get("not detected", 0)),
                        smax=float(s.max()) if len(s) else 0, n08=int((s >= 0.8).sum()), n06=int((s >= 0.6).sum()),
                        hmed=float(np.median(m[:, ix["h"]])) if len(m) else 0, hmax=float(m[:, ix["h"]].max()) if len(m) else 0,
                        rmed=float(np.median(m[:, ix["r"]])) if len(m) else 0, crowd=float(m[:, ix["crowd"]].mean()) if len(m) else 0, whys=w))
by = collections.defaultdict(list)
for o in out:
    by[o["main"]].append(o)
for k, L in sorted(by.items(), key=lambda x: -len(x[1])):
    print(f"== {k}: {len(L)} men | crew sizes {dict(collections.Counter(o['n'] for o in L))} | light {dict(collections.Counter(o['cls'] for o in L))}")
    for o in L:
        print(f"   {o['seed']} {o['cls']:4s} crew {o['n']} man {o['k']} | frames {o['frames']:3d} (not det {o['nd']:3d}) smax {o['smax']:.2f} n>=.8 {o['n08']:3d} n>=.6 {o['n06']:3d} | h med {o['hmed']:4.1f} max {o['hmax']:4.1f} px | range {o['rmed']:5.1f} | crowd {o['crowd']:.2f} | {dict(sorted(o['whys'].items(), key=lambda x: -x[1])[:4])}")
