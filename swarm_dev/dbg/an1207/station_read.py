"""Read the stand-off geometry probe (c40/stprobe/*.json): how well is a man inside the park seen from 64-76 m, by the angle
between the view and the panel rows (0 = along the rows, 90 = across)?   python3 dbg/an1207/station_read.py"""
import json, glob, collections
import numpy as np
rows = []
inst = collections.defaultdict(dict)
for f in glob.glob("/root/swarm_dev/c40/stprobe/*.json"):
    try:
        r = json.load(open(f))
    except Exception:
        continue
    for s in r.get("shots", []):
        me = next((q for q in s["seen"] if q[0] == s["man"]), None)
        px = (me[4] - me[2]) if me else 0.0
        sc = me[5] if me else 0.0
        rows.append(dict(seed=r["seed"], t=s["t"], man=s["man"], ang=s["row_angle"], px=px, sc=sc, hole=s["hole_m"], tilt=s["tilt"], r=s["r"], crew=r["crew"]))
        inst[(r["seed"], s["t"], s["man"])][s["bearing"]] = (px, sc, s["row_angle"])
print(f"seeds {len(set(x['seed'] for x in rows))} | views {len(rows)} | man-moments {len(inst)}")
def line(name, sel):
    if not sel:
        return
    px = np.array([x["px"] for x in sel]); sc = np.array([x["sc"] for x in sel])
    print(f"  {name:26s} views {len(sel):5d} | not in the picture at all {100 * np.mean(px <= 0):4.1f}% | box >= 20 px {100 * np.mean(px >= 20):4.1f}% | found (score >= 0.5) {100 * np.mean(sc >= 0.5):4.1f}%"
          f" | REPORTABLE (score >= 0.8, box >= 20 px) {100 * np.mean((sc >= 0.8) & (px >= 20)):4.1f}% | median box {np.median(px):.0f} px")
print("by the angle between the view and the rows:")
for a in (0.0, 30.0, 60.0, 90.0):
    line(f"row angle {a:.0f}", [x for x in rows if abs(x["ang"] - a) < 1])
print("men within 15 m of the way in:")
for a in (0.0, 30.0, 60.0, 90.0):
    line(f"row angle {a:.0f}", [x for x in rows if abs(x["ang"] - a) < 1 and x["hole"] < 15])
print("men deeper in the park (>= 15 m from the way in):")
for a in (0.0, 30.0, 60.0, 90.0):
    line(f"row angle {a:.0f}", [x for x in rows if abs(x["ang"] - a) < 1 and x["hole"] >= 15])
# per man-moment: is there any flyable eye that makes him reportable; and the best eye's row angle
ok_any = ok_along = ok_across = have_along = 0
for k, v in inst.items():
    rep = {b: (px >= 20 and sc >= 0.8) for b, (px, sc, ang) in v.items()}
    ok_any += any(rep.values())
    along = [b for b, (px, sc, ang) in v.items() if ang <= 31]
    across = [b for b, (px, sc, ang) in v.items() if ang >= 59]
    have_along += bool(along)
    ok_along += any(rep[b] for b in along)
    ok_across += any(rep[b] for b in across)
n = len(inst)
print(f"per man-moment ({n}): reportable from at least one flyable eye {100 * ok_any / n:.1f}% | from an eye within 30 deg of the rows {100 * ok_along / n:.1f}% (such an eye exists for {100 * have_along / n:.1f}%)"
      f" | from an eye 60-90 deg off the rows {100 * ok_across / n:.1f}%")
# number of flyable sectors per man-moment
c = collections.Counter(len(v) for v in inst.values())
print("flyable 30-degree sectors per man-moment:", dict(sorted(c.items())))
