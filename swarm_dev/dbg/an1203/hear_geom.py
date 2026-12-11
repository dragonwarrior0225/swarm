"""Geometry of first hearing (funnel logs): for every man who heard the drone, where the drone was relative to him and
to its own direction of travel at that moment, whether a wide frame had shown him (>= 8 px inside) or detected him
before, and what became of him.  python3 hear_geom.py [DIR] [night|day]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
when = sys.argv[2] if len(sys.argv) > 2 else "night"
CAND = {"thermal": 0.35, "ncol": 0.5, "day": 0.35}
rows = []
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    if r["night"] != (when == "night") or r["threats"] == 0: continue
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    tl = r["timeline"]
    for k in range(r["threats"]):
        seq = [(row[0], row[1], row[2 + k]) for row in tl if len(row) > 2 + k and row[2 + k] is not None]
        ins = [x for x in seq if x[2][3] == 1]
        if not ins: continue
        t_in = ins[0][0]
        hear = next((x for x in ins if x[2][4] == 1), None)
        frames = [(w["t"], m, w) for w in r["wide"] for m in w["men"] if m[0] == k and m[3] == 1]
        t_seen = next((t for t, m, w in frames if min(m[1], m[2]) >= 6), None)
        t_det = next((t for t, m, w in frames if len(m) > 6 and m[5] in (0, 1) and m[6] >= CAND[w["net"]]), None)
        reads = [x for x in r["reads"] if x.get("true") == k]
        t_zoom = reads[0]["t"] if reads else None
        rec = dict(seed=r["seed"], k=k, crew=r["threats"], missed=k not in got, t_in=t_in, t_seen=t_seen, t_det=t_det, t_zoom=t_zoom)
        if hear is not None:
            t_h, dr, m = hear
            # drone's direction of travel: displacement over the previous 2 s
            prev = next((row[1] for row in tl if abs(row[0] - (t_h - 2.0)) < 0.6), None)
            ang = None
            if prev is not None:
                v = (dr[0] - prev[0], dr[1] - prev[1]); sp = math.hypot(*v)
                to = (m[0] - dr[0], m[1] - dr[1])
                if sp > 2.0:
                    ang = abs(math.degrees(math.atan2(v[0] * to[1] - v[1] * to[0], v[0] * to[0] + v[1] * to[1])))
            rec.update(t_hear=t_h, hear_ground=round(math.hypot(m[0] - dr[0], m[1] - dr[1]), 1), hear_3d=m[6], ang=ang, stage=m[2],
                       seen_before=t_seen is not None and t_seen <= t_h, det_before=t_det is not None and t_det <= t_h,
                       zoom_before=t_zoom is not None and t_zoom <= t_h, since_in=round(t_h - t_in, 1))
        rows.append(rec)
print(when, "men inside at some time:", len(rows), "missed", sum(r["missed"] for r in rows))
H = [r for r in rows if "t_hear" in r]
print("heard the drone:", len(H), " never heard:", len(rows) - len(H), "(missed", sum(r["missed"] for r in rows if "t_hear" not in r), ")")
def show(name, sel):
    n = len(sel); m = sum(r["missed"] for r in sel)
    print(f"  {name:58s} {n:4d}  missed {m:3d} ({100 * m / max(1, n):4.1f}%)")
show("zoomed before he heard", [r for r in H if r["zoom_before"]])
show("detected (not zoomed) before he heard", [r for r in H if r["det_before"] and not r["zoom_before"]])
show("in a frame >= 6 px, not detected, before he heard", [r for r in H if r["seen_before"] and not r["det_before"]])
show("never in a frame before he heard", [r for r in H if not r["seen_before"] and not r["det_before"]])
U = [r for r in H if not r["det_before"]]
print("men who heard before any detection:", len(U))
bins = [("ahead (0-30 deg off the travel direction)", 0, 30), ("ahead-side (30-60)", 30, 60), ("abeam (60-120)", 60, 120), ("behind (120-180)", 120, 181)]
for name, a, b in bins:
    show("drone moving, man " + name, [r for r in U if r["ang"] is not None and a <= r["ang"] < b])
show("drone slow / hovering (zooming, lingering)", [r for r in U if r["ang"] is None])
show("... heard within 5 s of stepping inside", [r for r in U if r["since_in"] <= 5])
for name, a, b in (("ground distance < 20 m", 0, 20), ("20-30 m", 20, 30), ("30-40 m", 30, 40), ("40+ m", 40, 999)):
    show("heard-before-detected, " + name, [r for r in U if a <= r["hear_ground"] < b])
json.dump(rows, open(f"/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/hear_rows_{when}.json", "w"))
