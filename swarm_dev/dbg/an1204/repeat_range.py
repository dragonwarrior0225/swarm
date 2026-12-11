"""v100 night logs: is a man reported from afar repeated more often?  For every valid report: the range of the close-up it
was made on, the moon light, the crew size, and whether that man was reported again later (a repeat FA).
  python repeat_range.py [DIRS] [day]"""
import json, glob, os, sys, collections, math
import numpy as np
os.chdir("/root/swarm_dev")
DIRS = sys.argv[1] if len(sys.argv) > 1 else "a100,f5_v100,f6_v100"
DAY = len(sys.argv) > 2 and sys.argv[2] == "day"
lux = json.load(open("c40/moon_lux.json"))
def lc(s):
    if DAY: return "day"
    v = lux[s][0]
    return "dark" if v < 0.0111 else "dim" if v < 0.0226 else "moonlit"
R = collections.defaultdict(list); seeds = collections.Counter()
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        s = os.path.basename(f)[:-5]
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if bool(r.get("night")) == DAY or not r.get("threats") or "reads" not in r or (not DAY and s not in lux):
            continue
        c = lc(s); seeds[c] += 1
        first = {}; rep = collections.Counter(); later_sight = collections.Counter(); later_hold = collections.Counter()
        for x in r["reads"]:
            Tq = x.get("true")
            if not isinstance(Tq, int):
                continue
            d = x.get("drone"); xy = x.get("true_xy") or x.get("xy")
            rng = math.hypot(xy[0] - d[0], xy[1] - d[1]) if d and xy else None
            if x.get("report"):
                if Tq in first:
                    rep[Tq] += 1
                else:
                    box = x.get("box") or [0, 0, 0, 0]
                    first[Tq] = (rng, x.get("t"), float(x.get("p") or 0), max(box[2] - box[0], box[3] - box[1]), x.get("why"))
            elif Tq in first and "who" in x:
                later_sight[Tq] += 1
        for m, (rng, t, p, size, why) in first.items():
            R[c].append((rng if rng is not None else -1, rep[m] > 0, int(r["threats"]), t, p, size, later_sight[m]))
for c in (("day",) if DAY else ("dark", "dim", "moonlit")):
    v = R[c]
    if not v: continue
    rng = np.array([a[0] for a in v]); rp = np.array([a[1] for a in v]); crew = np.array([a[2] for a in v]); size = np.array([a[5] for a in v]); ls = np.array([a[6] for a in v])
    print(f"\n{c}: {seeds[c]} theft seeds, {len(v)} men reported, repeated later {int(rp.sum())} ({rp.mean():.3f})")
    for lo, hi in ((0, 20), (20, 30), (30, 40), (40, 55), (55, 75), (75, 999)):
        m = (rng >= lo) & (rng < hi)
        if m.sum():
            print(f"   first report from {lo:3d}-{hi:3d} m: men {m.sum():5d} ({m.mean():.2f})  repeated {int(rp[m].sum()):3d} ({rp[m].mean():.3f})   later sightings held per man {ls[m].mean():.2f}  median box {np.median(size[m]):.0f} px")
    for lo, hi in ((0, 60), (60, 100), (100, 150), (150, 999)):
        m = (size >= lo) & (size < hi)
        if m.sum():
            print(f"   report box {lo:3d}-{hi:3d} px: men {m.sum():5d}  repeated {int(rp[m].sum()):3d} ({rp[m].mean():.3f})")
    for k in (1, 2, 3, 4):
        m = crew == k if k < 4 else crew >= 4
        if m.sum():
            print(f"   crew {k}{'+' if k == 4 else ' '}: men {m.sum():5d}  repeated {int(rp[m].sum()):3d} ({rp[m].mean():.3f})")
