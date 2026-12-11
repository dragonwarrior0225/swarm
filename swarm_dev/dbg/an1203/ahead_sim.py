"""Geometry check on logged night patrols: thermal frames (1 Hz) holding each man while inside when the drone faces
the point D metres further along its own (logged) path, instead of the way it flies.
python ahead_sim.py DIRS D1,D2,...  [min_turn_only]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
DS = [float(x) for x in sys.argv[2].split(",")]
TILT = math.radians(33.0); HH = math.tan(math.radians(17.9)); HV = math.tan(math.radians(14.5)); HAG = 17.0
def in_view(drone, head, man):
    dx, dy = man[0] - drone[0], man[1] - drone[1]
    f = dx * math.sin(head) + dy * math.cos(head)
    l = dx * math.cos(head) - dy * math.sin(head)
    h = HAG - 0.9
    zc = f * math.cos(TILT) + h * math.sin(TILT)
    if zc <= 1.0: return False
    yc = -f * math.sin(TILT) + h * math.cos(TILT)
    return abs(l) / zc <= HH * 0.94 and abs(yc) / zc <= HV * 0.94
res = collections.defaultdict(list); nseed = 0
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        tl = r["timeline"]
        if len(tl) < 10: continue
        nseed += 1
        P = np.array([row[1][:2] for row in tl], dtype=float)
        n = len(P)
        V = np.zeros_like(P); V[1:-1] = (P[2:] - P[:-2]) / 2.0
        sp = np.hypot(V[:, 0], V[:, 1]); hd = np.arctan2(V[:, 0], V[:, 1])
        seg = np.hypot(*(P[1:] - P[:-1]).T); arc = np.concatenate([[0.0], np.cumsum(seg)])
        heads = {}
        for d in DS:
            hh = np.array(hd)
            for i in range(1, n - 1):
                j = int(np.searchsorted(arc, arc[i] + d))
                if j >= n: continue
                s = (arc[i] + d - arc[j - 1]) / max(arc[j] - arc[j - 1], 1e-6)
                L = P[j - 1] + s * (P[j] - P[j - 1])
                if float(np.hypot(*(L - P[i]))) < 6.0: continue
                hh[i] = math.atan2(L[0] - P[i][0], L[1] - P[i][1])
            heads[d] = hh
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins: continue
            plain = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                        if m[0] == k and m[3] and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5)
            cnt = [0] * (1 + len(DS))
            for i in ins:
                if i < 1 or i + 1 >= n or sp[i] < 2.0: continue
                man = tl[i][2 + k][:2]
                cnt[0] += in_view(P[i], hd[i], man)
                for q, d in enumerate(DS):
                    cnt[1 + q] += in_view(P[i], heads[d][i], man)
            res["got" if k in got else "MISSED"].append((plain, cnt))
def bk(x): return "0" if x == 0 else "1" if x == 1 else "2-3" if x <= 3 else "4-7" if x <= 7 else "8+"
print("night theft seeds", nseed)
for key in ("MISSED", "got"):
    rows = res[key]
    for name, sel in (("all", lambda x: True), ("no plain thermal frame", lambda x: x[0] == 0), ("1-3 plain frames", lambda x: 1 <= x[0] <= 3)):
        rr = [x for x in rows if sel(x)]
        if key == "got" and name != "all": continue
        for q, lab in enumerate(["straight"] + ["ahead %g m" % d for d in DS]):
            c = collections.Counter(bk(x[1][q]) for x in rr)
            print(key, "%-22s" % name, len(rr), "%-12s" % lab, [c.get(z, 0) for z in ("0", "1", "2-3", "4-7", "8+")],
                  "" if q == 0 else "gain>=2: %d loss>=2: %d" % (sum(1 for x in rr if x[1][q] >= x[1][0] + 2), sum(1 for x in rr if x[1][q] <= x[1][0] - 2)))
