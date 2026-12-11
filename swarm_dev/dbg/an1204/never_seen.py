"""Night men never zoomed with 0 thermal frames: where were they relative to the thermal footprint?
For every second inside the fence: forward f / sideways l from the drone (heading = flight direction), and how far the
man is from the footprint trapezoid (10-29 m ahead, half-width 6.4 m near -> 10.8 m far).  Prints, per man, the closest
he ever came to the footprint, the kind of miss, his stage and reaction then, and how long he was inside.
  python never_seen.py DIRS [LUX_LO LUX_HI] [MAXREAL]"""
import json, glob, os, sys, math, collections
import numpy as np
os.chdir("/root/swarm_dev")
LUX_LO = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
LUX_HI = float(sys.argv[3]) if len(sys.argv) > 3 else 9.0
MAXREAL = int(sys.argv[4]) if len(sys.argv) > 4 else 0
lux = json.load(open("c40/moon_lux.json"))
NEAR, FAR, HW0, HW1 = 10.0, 28.9, 6.4, 10.8


def miss(f, l):
    """(metres outside the footprint, kind)."""
    hw = HW0 + (HW1 - HW0) * (min(max(f, NEAR), FAR) - NEAR) / (FAR - NEAR)
    df = 0.0 if NEAR <= f <= FAR else (NEAR - f if f < NEAR else f - FAR)
    dl = max(0.0, abs(l) - hw)
    kind = "in" if df == 0 and dl == 0 else "side" if df == 0 else ("behind/below" if f < NEAR else "too far ahead") if dl == 0 else \
        ("side+behind" if f < NEAR else "side+ahead")
    return math.hypot(df, dl), kind


kinds = collections.Counter(); out = []; allmen = collections.Counter()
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
        tl = r["timeline"]
        P = np.array([row[1][:2] for row in tl], dtype=float); n = len(P)
        V = np.zeros_like(P); V[1:-1] = (P[2:] - P[:-2]) / 2.0
        sp = np.hypot(V[:, 0], V[:, 1]); hd = np.arctan2(V[:, 0], V[:, 1])
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        zoomed = {x.get("true") for x in r["reads"] if isinstance(x.get("true"), int)}
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins:
                continue
            allmen["got" if k in got else "zoomed" if k in zoomed else "never"] += 1
            if k in got or k in zoomed:
                continue
            real = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3] and max(m[1], m[2]) >= 10)
            if real > MAXREAL:
                continue
            ncol = sum(1 for w in r["wide"] if w["net"] != "thermal" for m in w["men"] if m[0] == k and m[3] and max(m[1], m[2]) >= 10)
            best = (1e9, None, None)
            secs_in = 0
            for i in ins:
                if i < 1 or i + 1 >= n or sp[i] < 1.0:
                    continue
                m = tl[i][2 + k]
                dx, dy = m[0] - P[i][0], m[1] - P[i][1]
                f = dx * math.sin(hd[i]) + dy * math.cos(hd[i]); l = dx * math.cos(hd[i]) - dy * math.sin(hd[i])
                d, kind = miss(f, l)
                secs_in += kind == "in"
                if d < best[0]:
                    best = (d, kind, (tl[i][0], round(f, 1), round(l, 1), m[2], m[5], m[4]))
            stages = collections.Counter(tl[i][2 + k][2] for i in ins)
            react = collections.Counter(tl[i][2 + k][5] for i in ins if tl[i][2 + k][5])
            dmin = min(tl[i][2 + k][6] for i in ins)
            kinds[best[1] if best[0] > 0 else "in (geometry says seen)"] += 1
            out.append((s[:8], k, real, ncol, len(ins), tl[ins[0]][0], tl[ins[-1]][0], round(best[0], 1), best[1], best[2], secs_in, round(dmin, 1),
                        dict(stages.most_common(3)), dict(react)))
print("men inside at some time:", dict(allmen))
print(f"never zoomed, thermal frames <= {MAXREAL}: {len(out)}; closest miss by kind:", dict(kinds))
for o in out[:60]:
    print(f"  {o[0]} man {o[1]} thermal {o[2]} colour {o[3]} inside {o[4]:3d} s (t {o[5]:.0f}-{o[6]:.0f}) | closest to footprint {o[7]:5.1f} m {str(o[8]):14s} at {o[9]}"
          f" | geometric in-secs {o[10]} | nearest drone {o[11]} m | {o[12]} {o[13]}")
