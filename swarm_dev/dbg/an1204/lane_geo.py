"""Why do night men get no thermal frame?  Geometry on logged v100 patrols (1 Hz timeline of drone and men).
For every man while inside the fence:
  real      thermal frames that held him (judge box, longer side >= 10 px) - from the log;
  abeam     each time the drone passes him (he goes from ahead to behind), his sideways offset from the flight line;
            strong zone |offset| <= 6.4 m (in the thermal frame at any range 10-29 m ahead), weak 6.4-10.8 m (far part
            of the frame only), dead > 10.8 m (never in the thermal frame of a drone flying straight, tilt -45, 17 m up);
  sim       thermal frames by pure geometry on the logged path (base), and with the SECOND HALF of the flight moved
            sideways by half a lane spacing (12.5 m across the lane axis): lanes interleaved instead of flown again.
  python lane_geo.py DIRS [LUX_LO LUX_HI]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
LUX_LO = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
LUX_HI = float(sys.argv[3]) if len(sys.argv) > 3 else 9.0
lux = json.load(open("c40/moon_lux.json"))
TILT = math.radians(45.0); HH = math.tan(math.radians(17.9)); HV = math.tan(math.radians(14.5)); HAG = 17.0
SHIFT = 12.5


def rel(drone, head, man):
    dx, dy = man[0] - drone[0], man[1] - drone[1]
    return dx * math.sin(head) + dy * math.cos(head), dx * math.cos(head) - dy * math.sin(head)


def in_view(f, l):
    h = HAG - 0.9
    zc = f * math.cos(TILT) + h * math.sin(TILT)
    if zc <= 1.0:
        return False
    yc = -f * math.sin(TILT) + h * math.cos(TILT)
    return abs(l) / zc <= HH * 0.94 and abs(yc) / zc <= HV * 0.94


res = collections.defaultdict(list); nseed = 0
for D in sys.argv[1].split(","):
    for fn in sorted(glob.glob(f"c40/{D}/*.json")):
        s = os.path.basename(fn)[:-5]
        if s not in lux or not (LUX_LO <= lux[s][0] < LUX_HI):
            continue
        try:
            r = json.load(open(fn))
        except Exception:
            continue
        if not r["night"] or not r["threats"] or "timeline" not in r or len(r["timeline"]) < 30:
            continue
        nseed += 1
        tl = r["timeline"]
        P = np.array([row[1][:2] for row in tl], dtype=float); n = len(P)
        V = np.zeros_like(P); V[1:-1] = (P[2:] - P[:-2]) / 2.0
        sp = np.hypot(V[:, 0], V[:, 1]); hd = np.arctan2(V[:, 0], V[:, 1])
        fly = np.flatnonzero((np.hypot(P[:, 0], P[:, 1]) > 12.0) & (sp > 1.5))
        if len(fly) < 20:
            continue
        mid = fly[len(fly) // 2]
        # lane axis per second: heading folded to [0, 180), its perpendicular with a fixed sign
        ax = np.mod(hd, math.pi)
        across = np.stack([np.cos(ax), -np.sin(ax)], axis=1)
        P2 = P.copy(); P2[mid:] = P[mid:] + SHIFT * across[mid:]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        zoomed = {x.get("true") for x in r["reads"] if isinstance(x.get("true"), int)}
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins:
                continue
            real = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3] and max(m[1], m[2]) >= 10)
            base = sim = 0
            abeam = []
            prev = None
            for i in ins:
                if i < 1 or i + 1 >= n or sp[i] < 1.5:
                    prev = None
                    continue
                man = tl[i][2 + k][:2]
                f, l = rel(P[i], hd[i], man)
                if prev is not None and prev[0] == i - 1 and prev[1] > 0 >= f and abs(l) < 40:
                    abeam.append(abs(l))
                prev = (i, f)
                for half in (0.0, 0.5):                   # thermal on every other feed frame: one per second, at a varying phase
                    if half != (0.5 if i % 2 else 0.0):
                        continue
                    f1, l1 = rel(P[i] + V[i] * half, hd[i], man)
                    base += in_view(f1, l1)
                    f2, l2 = rel(P2[i] + V[i] * half, hd[i], man)
                    sim += in_view(f2, l2)
            key = "got" if k in got else "missed, zoomed" if k in zoomed else "missed, NEVER zoomed"
            res[key].append(dict(real=real, base=base, sim=sim, abeam=abeam, inside_s=len(ins), seed=s))
print(f"{nseed} night theft seeds with lux in [{LUX_LO}, {LUX_HI})")
def bk(x): return 0 if x == 0 else 1 if x <= 3 else 2
for key in ("missed, NEVER zoomed", "missed, zoomed", "got"):
    rows = res[key]
    if not rows:
        continue
    c_real = collections.Counter(bk(x["real"]) for x in rows); c_base = collections.Counter(bk(x["base"]) for x in rows)
    c_sim = collections.Counter(bk(x["sim"]) for x in rows)
    mn = [min(x["abeam"]) if x["abeam"] else None for x in rows]
    zone = collections.Counter("no pass" if m is None else "strong" if m <= 6.4 else "weak" if m <= 10.8 else "dead" for m in mn)
    npass = np.mean([len(x["abeam"]) for x in rows])
    strong_passes = np.mean([sum(a <= 6.4 for a in x["abeam"]) for x in rows])
    print(f"  {key:22s} n {len(rows):4d} | thermal frames 0/1-3/4+: logged {c_real[0]:3d}/{c_real[1]:3d}/{c_real[2]:3d}  geometry {c_base[0]:3d}/{c_base[1]:3d}/{c_base[2]:3d}"
          f"  interleaved 2nd half {c_sim[0]:3d}/{c_sim[1]:3d}/{c_sim[2]:3d}")
    print(f"  {'':22s}        | nearest pass: strong {zone['strong']}  weak {zone['weak']}  dead {zone['dead']}  never passed {zone['no pass']}"
          f" | passes per man {npass:.1f}, of them strong {strong_passes:.1f} | inside for median {np.median([x['inside_s'] for x in rows]):.0f} s")
json.dump({k: v for k, v in res.items()}, open("/root/swarm_dev/dbg/an1204/lane_geo_rows.json", "w"))
