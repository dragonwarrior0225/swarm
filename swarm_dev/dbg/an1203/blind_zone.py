"""Night men with no plain thermal frame: where they stood relative to the drone's path while inside.
For each: the drone's nearest ground distance (dmin), and among moments the drone was moving >= 2 m/s the best
thermal-cone miss: min over time of (|lateral| - half-width at that forward distance) for forward in [16, 48] m.
python blind_zone.py DIRS"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); rows = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        tl = r["timeline"]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        nmen = max(len(row) - 2 for row in tl)
        for k in range(nmen):
            ins = [i for i, row in enumerate(tl) if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins: continue
            plain = sum(1 for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                        if m[0] == k and m[3] and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5)
            if plain > 0: continue
            dmin, miss, near_t = 1e9, 1e9, None
            ahead_small = 1e9     # nearest forward distance at which he was within +-8 m of the travel line, ahead of the drone
            for i in ins:
                if i < 1 or i + 1 >= len(tl): continue
                dr, mn = tl[i][1], tl[i][2 + k]
                dx, dy = mn[0] - dr[0], mn[1] - dr[1]
                d = math.hypot(dx, dy)
                if d < dmin: dmin, near_t = d, tl[i][0]
                vx, vy = tl[i + 1][1][0] - tl[i - 1][1][0], tl[i + 1][1][1] - tl[i - 1][1][1]
                sp = math.hypot(vx, vy) / 2.0
                if sp < 2.0: continue
                ux, uy = vx / (2 * sp), vy / (2 * sp)
                fwd = dx * ux + dy * uy; lat = abs(dx * uy - dy * ux)
                if 16.0 <= fwd <= 48.0:
                    half = 7.4 + (fwd - 16.0) * (17.3 - 7.4) / 32.0
                    miss = min(miss, lat - half)
            kind = ("far: drone never within 30 m" if dmin > 30 else
                    "in the cone by geometry (>=1 frame expected)" if miss <= 0 else
                    "passed within 15 m, never in the forward cone" if dmin <= 15 else
                    "passed at 15-30 m, never in the forward cone")
            C[(k in got, kind)] += 1
            rows.append((k in got, kind, round(dmin, 1), round(miss, 1), len(ins), str(r["seed"])[:8], k, near_t))
print(sum(v for (g, _), v in C.items() if not g), "missed men with no plain thermal frame;", sum(v for (g, _), v in C.items() if g), "got")
for key, v in sorted(C.items(), key=lambda z: (z[0][0], -z[1])): print("  ", "got   " if key[0] else "MISSED", "%-48s" % key[1], v)
if len(sys.argv) > 2:
    for q in sorted(rows): print("     ", q)
