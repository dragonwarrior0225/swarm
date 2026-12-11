"""Geometry check on logged night patrols: with the drone's logged path, how many thermal frames would hold each man
(while he is inside) if the heading (a) follows the travel direction, (b) swings (0, +A, 0, -A) each thermal frame at
1 Hz, (c) the same at 2 Hz (every frame thermal).  python thermal_sim.py DIRS [A_DEG]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
A = math.radians(float(sys.argv[2])) if len(sys.argv) > 2 else math.radians(15.0)
TILT = math.radians(33.0); HH = math.tan(math.radians(17.9)); HV = math.tan(math.radians(14.5)); HAG = 17.0
def in_view(drone, head, man):
    dx, dy = man[0] - drone[0], man[1] - drone[1]
    f = dx * math.sin(head) + dy * math.cos(head)          # forward (heading as compass bearing: east = sin)
    l = dx * math.cos(head) - dy * math.sin(head)          # to the right
    h = HAG - 0.9
    zc = f * math.cos(TILT) + h * math.sin(TILT)
    if zc <= 1.0: return False
    yc = -f * math.sin(TILT) + h * math.cos(TILT)
    return abs(l) / zc <= HH * 0.94 and abs(yc) / zc <= HV * 0.94
def interp(tl, t):
    i = int(math.floor(t)) - int(tl[0][0])
    i = max(0, min(len(tl) - 2, i))
    a, b = tl[i], tl[i + 1]
    s = (t - a[0]) / max(b[0] - a[0], 1e-6)
    return a, b, s
res = collections.defaultdict(list)
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        tl = r["timeline"]
        if len(tl) < 5: continue
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        first_rep = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q.get("who"): first_rep.setdefault(q["who"]["thief"], q["t"])
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            if not any(len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3] for row in tl): continue
            real_plain = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                             if m[0] == k and m[3] and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5)
            real_in = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3] and max(m[1], m[2]) >= 10)
            cnt = [0, 0, 0]
            tend = first_rep.get(k, 1e9)
            for i in range(1, len(tl) - 1):
                for half in (0, 1):
                    t = tl[i][0] + 0.5 * half
                    if t > tend: continue
                    a, b = tl[i], tl[i + 1]
                    s = 0.5 * half
                    if len(a) <= 2 + k or len(b) <= 2 + k or a[2 + k] is None or b[2 + k] is None: continue
                    if not a[2 + k][3]: continue
                    drone = [a[1][0] + s * (b[1][0] - a[1][0]), a[1][1] + s * (b[1][1] - a[1][1])]
                    man = [a[2 + k][0] + s * (b[2 + k][0] - a[2 + k][0]), a[2 + k][1] + s * (b[2 + k][1] - a[2 + k][1])]
                    vx, vy = tl[i + 1][1][0] - tl[i - 1][1][0], tl[i + 1][1][1] - tl[i - 1][1][1]
                    if math.hypot(vx, vy) / 2.0 < 2.0: continue          # hovering / zooming: heading unknown
                    head = math.atan2(vx, vy)
                    if half == 0:
                        cnt[0] += in_view(drone, head, man)
                        ph = int(round(tl[i][0])) % 4
                        cnt[1] += in_view(drone, head + (0, A, 0, -A)[ph], man)
                    ph2 = int(round(t * 2)) % 4
                    cnt[2] += in_view(drone, head + (0, A, 0, -A)[ph2], man)
            res["got" if k in got else "MISSED"].append((real_plain, real_in, cnt[0], cnt[1], cnt[2], str(r["seed"])[:8], k))
def b(n): return "0" if n == 0 else "1" if n == 1 else "2-3" if n <= 3 else "4-7" if n <= 7 else "8+"
for key in ("MISSED", "got"):
    rows = res[key]
    print(key, len(rows))
    for name, j in (("real plain frames", 0), ("real in-frame >=10px", 1), ("sim (a) straight 1 Hz", 2), ("sim (b) swing 1 Hz", 3), ("sim (c) swing 2 Hz", 4)):
        c = collections.Counter(b(x[j]) for x in rows)
        print("   %-24s" % name, {q: c.get(q, 0) for q in ("0", "1", "2-3", "4-7", "8+")})
rows = res["MISSED"]
print("missed men with 0 real plain frames:", sum(1 for x in rows if x[0] == 0))
for name, j in (("sim (a)", 2), ("sim (b)", 3), ("sim (c)", 4)):
    c = collections.Counter(b(x[j]) for x in rows if x[0] == 0)
    print("   %-10s" % name, {q: c.get(q, 0) for q in ("0", "1", "2-3", "4-7", "8+")})
# agreement of sim (a) with the real in-frame count
allr = res["MISSED"] + res["got"]
print("sim(a) vs real in-frame: corr", round(float(np.corrcoef([x[1] for x in allr], [x[2] for x in allr])[0, 1]), 3),
      "mean real", round(float(np.mean([x[1] for x in allr])), 1), "mean sim", round(float(np.mean([x[2] for x in allr])), 1))
