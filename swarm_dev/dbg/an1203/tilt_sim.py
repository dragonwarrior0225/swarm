"""Thermal tilt study on logged night patrols.
1. From the logs: how often is a man's thermal box "plain" (person >= 0.85, IoU >= .5) by box height (px)?
2. Geometry on the logged paths (drone and men once a second): for tilts T, thermal frames (1 a second) holding each man
   while inside and BEFORE he first hears the drone, weighted by the plain rate at his box height then.
   python tilt_sim.py DIRS [T1,T2,...]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
TS = [float(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "33,30,27,24").split(",")]
HH = math.tan(math.radians(17.9)); HV = math.tan(math.radians(14.5)); HAG = 17.0; F = 989.0
logs = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        try: r = json.load(open(f))
        except Exception: continue
        if r["night"] and r["threats"] and len(r["timeline"]) >= 10: logs.append(r)
# 1. plain rate by box height
HB = (8, 12, 16, 20, 25, 32, 45, 70)
cnt = collections.defaultdict(lambda: [0, 0, 0])
for r in logs:
    for w in r["wide"]:
        if w["net"] != "thermal": continue
        for m in w["men"]:
            if not m[3]: continue
            h = max(m[1], m[2])
            b = sum(h >= e for e in HB)
            c = cnt[b]; c[0] += 1
            if len(m) > 7 and m[5] == 0 and m[6] >= 0.6: c[1] += 1
            if len(m) > 7 and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5: c[2] += 1
print("thermal boxes of men inside, by longer side (px): n, share detected >= 0.6, share plain (>= 0.85, IoU .5)")
rate = {}
for b in range(len(HB) + 1):
    n, d, p = cnt[b]
    rate[b] = p / n if n >= 20 else 0.0
    lab = f"<{HB[0]}" if b == 0 else f">={HB[b - 1]}"
    print(f"   {lab:6s} n {n:6d}  detected {d / max(1, n):.2f}  plain {p / max(1, n):.2f}")
def view(drone, head, man, tilt):
    dx, dy = man[0] - drone[0], man[1] - drone[1]
    f = dx * math.sin(head) + dy * math.cos(head); l = dx * math.cos(head) - dy * math.sin(head)
    h = HAG - 0.9
    zc = f * math.cos(tilt) + h * math.sin(tilt)
    if zc <= 1.0: return None
    yc = -f * math.sin(tilt) + h * math.cos(tilt)
    if abs(l) / zc <= HH * 0.94 and abs(yc) / zc <= HV * 0.94:
        return F * 1.5 / math.sqrt(f * f + l * l + h * h)          # box height px (a man at work ~1.5 m tall in the picture)
    return None
res = collections.defaultdict(list)
for r in logs:
    tl = r["timeline"]
    P = np.array([row[1][:2] for row in tl], dtype=float); n = len(P)
    V = np.zeros_like(P); V[1:-1] = (P[2:] - P[:-2]) / 2.0
    sp = np.hypot(V[:, 0], V[:, 1]); hd = np.arctan2(V[:, 0], V[:, 1])
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    for k in range(max(len(row) - 2 for row in tl)):
        ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
        if not ins: continue
        i_hear = next((i for i in ins if tl[i][2 + k][4] == 1), 10 ** 9)
        out = []
        for T in TS:
            tilt = math.radians(T); e_before = 0.0; e_all = 0.0; n_before = 0
            for i in ins:
                if i < 1 or i + 1 >= n or sp[i] < 2.0: continue
                hpx = view(P[i], hd[i], tl[i][2 + k][:2], tilt)
                if hpx is None: continue
                p = rate[sum(hpx >= e for e in HB)]
                e_all += p
                if i <= i_hear: e_before += p; n_before += 1
            out.append((e_before, e_all, n_before))
        res["got" if k in got else "MISSED"].append(out)
print("\nnight theft seeds", len(logs), " men: missed", len(res["MISSED"]), "got", len(res["got"]))
for key in ("MISSED", "got"):
    rows = res[key]
    for q, T in enumerate(TS):
        eb = [x[q][0] for x in rows]; ea = [x[q][1] for x in rows]; nb = [x[q][2] for x in rows]
        print(f"{key:6s} tilt -{T:g}: in the cone before hearing: {sum(v > 0 for v in nb):4d} men;  expected plain frames before hearing >= 1: {sum(v >= 1 for v in eb):4d}  >= 2: {sum(v >= 2 for v in eb):4d}"
              f"  mean {sum(eb) / max(1, len(eb)):.2f} | expected plain frames in all >= 2: {sum(v >= 2 for v in ea):4d}  >= 4: {sum(v >= 4 for v in ea):4d}  mean {sum(ea) / max(1, len(ea)):.1f}")
