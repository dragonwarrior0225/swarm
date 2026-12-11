"""Geometry check on logged night patrols: thermal frames (1 Hz) that would hold each man while inside if, on the
LOOK_S seconds before each turn of the path, the drone faced a point LOOK_M metres into the next leg ("look into the
lane") instead of the way it flies.  python turn_sim.py DIRS [LOOK_M] [LOOK_S]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
LOOK_M = float(sys.argv[2]) if len(sys.argv) > 2 else 14.0
LOOK_S = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
WHICH = sys.argv[4] if len(sys.argv) > 4 else "all"
SHORT_M = 34.0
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
def ang(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)
res = collections.defaultdict(list); nturn = 0; nseed = 0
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
        # turns: direction 2 s before vs 2 s after differs by >= 50 deg, moving on both sides
        turns = []
        i = 3
        while i < n - 4:
            if sp[i - 2] >= 2.5 and sp[i + 2] >= 2.5 and ang(hd[i - 2], hd[i + 2]) >= math.radians(50):
                j = max(range(i - 1, min(i + 3, n - 3)), key=lambda q: ang(hd[q - 2], hd[q + 2]))
                turns.append((j, hd[j + 2]))
                i = j + 4
            else:
                i += 1
        nturn += len(turns)
        look = {}
        prev = None
        for j, hout in turns:
            leg = float(np.hypot(*(P[j] - P[prev]))) if prev is not None else 99.0
            prev = j
            if WHICH == "short" and leg >= SHORT_M: continue
            if WHICH == "long" and leg < SHORT_M: continue
            L = P[j] + LOOK_M * np.array([math.sin(hout), math.cos(hout)])
            for q in range(max(1, j - int(LOOK_S)), j + 1):
                look[q] = L
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins: continue
            plain = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                        if m[0] == k and m[3] and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5)
            a = b = extra = 0
            for i in ins:
                if i < 1 or i + 1 >= n or sp[i] < 2.0: continue
                man = tl[i][2 + k][:2]
                va = in_view(P[i], hd[i], man)
                if i in look:
                    Lp = look[i]
                    h2 = math.atan2(Lp[0] - P[i][0], Lp[1] - P[i][1])
                    vb = in_view(P[i], h2, man)
                else:
                    vb = va
                a += va; b += vb
            res["got" if k in got else "MISSED"].append((plain, a, b, str(r["seed"])[:8], k))
def bk(x): return "0" if x == 0 else "1" if x == 1 else "2-3" if x <= 3 else "4-7" if x <= 7 else "8+"
print("night theft seeds", nseed, "turns per seed", round(nturn / max(nseed, 1), 1), "LOOK_M", LOOK_M, "LOOK_S", LOOK_S, WHICH)
for key in ("MISSED", "got"):
    rows = res[key]
    for name, sel in (("all", lambda x: True), ("no plain thermal frame", lambda x: x[0] == 0), ("1-3 plain frames", lambda x: 1 <= x[0] <= 3)):
        rr = [x for x in rows if sel(x)]
        ca = collections.Counter(bk(x[1]) for x in rr); cb = collections.Counter(bk(x[2]) for x in rr)
        print(key, "%-24s" % name, len(rr), "| straight:", [ca.get(q, 0) for q in ("0", "1", "2-3", "4-7", "8+")], "| look into lane:", [cb.get(q, 0) for q in ("0", "1", "2-3", "4-7", "8+")],
              "| gain>=2:", sum(1 for x in rr if x[2] >= x[1] + 2), "loss>=2:", sum(1 for x in rr if x[2] <= x[1] - 2))
