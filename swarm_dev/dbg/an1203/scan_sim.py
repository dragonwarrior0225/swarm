"""Geometry check on logged v100 night patrols (funnel logs with a 1 Hz timeline): thermal frames that would hold each
man while he is inside the fence, for several dark-night sensing patterns flown along the SAME path:
  base   : thermal every other frame (2 Hz feed), camera facing the way the drone flies (v100)
  dark   : thermal 3 frames in 4, facing ahead
  zigNN  : thermal 3 in 4, heading swung +-NN degrees about the flight direction (triangle wave, PERIOD s)
Thermal camera: tilt -45, 35.8 x 29 deg, 17 m up.   python scan_sim.py DIRS [PERIOD_S] [LUX_MAX]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
PERIOD = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
LUX_MAX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0226
lux = json.load(open("c40/moon_lux.json"))
TILT = math.radians(45.0); HH = math.tan(math.radians(17.9)); HV = math.tan(math.radians(14.5)); HAG = 17.0
def in_view(drone, head, man):
    dx, dy = man[0] - drone[0], man[1] - drone[1]
    f = dx * math.sin(head) + dy * math.cos(head)
    l = dx * math.cos(head) - dy * math.sin(head)
    h = HAG - 0.9
    zc = f * math.cos(TILT) + h * math.sin(TILT)
    if zc <= 1.0: return False
    yc = -f * math.sin(TILT) + h * math.cos(TILT)
    return abs(l) / zc <= HH * 0.94 and abs(yc) / zc <= HV * 0.94
def tri(t):                      # triangle wave -1..1
    x = (t / PERIOD) % 1.0
    return 4 * x - 1 if x < 0.5 else 3 - 4 * x
POL = ["base", "dark", "zig20", "zig35", "zig45"]
res = collections.defaultdict(list); nseed = 0
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        s = os.path.basename(f)[:-5]
        if s not in lux or lux[s][0] >= LUX_MAX: continue
        r = json.load(open(f))
        if not r["night"] or not r["threats"] or "timeline" not in r: continue
        tl = r["timeline"]
        if len(tl) < 10: continue
        nseed += 1
        P = np.array([row[1][:2] for row in tl], dtype=float); n = len(P)
        V = np.zeros_like(P); V[1:-1] = (P[2:] - P[:-2]) / 2.0
        sp = np.hypot(V[:, 0], V[:, 1]); hd = np.arctan2(V[:, 0], V[:, 1])
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        zoomed = {x.get("true") for x in r["reads"] if isinstance(x.get("true"), int)}
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins: continue
            real = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3] and max(m[1], m[2]) >= 10)
            cnt = collections.Counter()
            for i in ins:
                if i < 1 or i + 1 >= n or sp[i] < 2.0: continue
                man = tl[i][2 + k][:2]
                for half in (0, 1):                               # two feed frames per second
                    t = i + 0.5 * half; fidx = 2 * i + half
                    pos = P[i] + V[i] * (0.5 * half)
                    if fidx % 2 == 0 and in_view(pos, hd[i], man): cnt["base"] += 1
                    if fidx % 4 != 3:
                        if in_view(pos, hd[i], man): cnt["dark"] += 1
                        for a in (20, 35, 45):
                            if in_view(pos, hd[i] + math.radians(a) * tri(t), man): cnt[f"zig{a}"] += 1
            res[(k in got, k in zoomed)].append((real,) + tuple(cnt[p] for p in POL))
def bk(x): return 0 if x == 0 else 1 if x <= 3 else 2
print(f"night theft funnel logs with lux < {LUX_MAX}: {nseed}   zigzag period {PERIOD} s")
print("thermal frames holding the man while inside (0 / 1-3 / 4+):  logged | " + " | ".join(POL))
for key, name in (((False, False), "MISSED, never zoomed"), ((False, True), "MISSED, zoomed"), ((True, True), "got")):
    rows = res[key]
    if not rows: continue
    out = []
    for j in range(1 + len(POL)):
        c = collections.Counter(bk(x[j]) for x in rows)
        out.append(f"{c[0]:3d}/{c[1]:3d}/{c[2]:3d}")
    print(f"  {name:22s} n {len(rows):3d}:  " + " | ".join(out))
