"""How missed men ended up on reported tracks (replay rows of rp_k223): the track's truth history.
   python3 dbg/an1207/swap_k223.py"""
import json, collections
import numpy as np
J = json.load(open("/root/swarm_dev/dbg/an1207/rp_k223.json"))
R = np.load("/root/swarm_dev/dbg/an1207/rp_k223.json.rows.npy")
C = "fl t c s other h w r hm inb lo hi tid hits tall sum_p sum_d best near age rep why kind who inside iou entry out_n stage done edge crowd mixed cx cy hag rp rd cls iou_t n lo_prev".split()
ix = {k: i for i, k in enumerate(C)}
kinds = collections.Counter()
for f, j in enumerate(J):
    if j["threats"] == 0:
        continue
    A = R[R[:, 0] == f]
    for k in range(j["threats"]):
        if k in j["valid"]:
            continue
        w = j["whys"].get(str(k)) or {}
        if w.get("taken:track", 0) + w.get("taken:again", 0) < 10:
            continue
        m = A[(A[:, ix["kind"]] == 1) & (A[:, ix["who"]] == k) & (A[:, ix["rep"]] == 1)]
        tids = collections.Counter(m[:, ix["tid"]].astype(int))
        print(f"{j['seed'][:10]} {j['cls']} crew {j['threats']} man {k} | reports {[(v['t'], v['verdict'], v['who'], v['proof']) for v in j['verdicts']]}")
        for tid, n in tids.most_common(2):
            T = A[A[:, ix["tid"]] == tid]
            T = T[np.argsort(T[:, ix["t"]])]
            hist = []
            for r in T:
                who = int(r[ix["who"]]) if r[ix["kind"]] == 1 else (-2 if r[ix["kind"]] == 2 else -1)
                if not hist or hist[-1][1] != who:
                    hist.append([round(r[ix["t"]], 1), who, 1, int(r[ix["rep"]]), round(r[ix["crowd"]])])
                else:
                    hist[-1][2] += 1
            print(f"    track {tid} ({n} rows of man {k} while reported) history [t, who(-1 none,-2 dog), rows, reported, crowd]: {hist[:12]}")
