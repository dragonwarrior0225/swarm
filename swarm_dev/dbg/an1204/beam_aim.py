"""Night 7x close-ups of v100: how far off the close-up's centre is the man (truth box), and does the close-up read him?
The infrared beam is 5.7 deg wide = a spot of radius ~151 px in the 640x480 close-up; outside it a dark night shows nothing.
  python beam_aim.py [DIRS]"""
import json, glob, os, sys, collections, math
import numpy as np
os.chdir("/root/swarm_dev")
DIRS = sys.argv[1] if len(sys.argv) > 1 else "a100,f5_v100,f6_v100"
lux = json.load(open("c40/moon_lux.json"))
def lc(s):
    v = lux[s][0]
    return "dark" if v < 0.0111 else "dim" if v < 0.0226 else "moonlit"
rows = collections.defaultdict(list); empty = collections.Counter(); tot = collections.Counter()
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        s = os.path.basename(f)[:-5]
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("night") or not r.get("threats") or "reads" not in r or s not in lux:
            continue
        c = lc(s)
        for x in r["reads"]:
            if "labs" not in x:
                continue
            tot[c] += 1
            th = [l for l in x["labs"] if l[0] == "thief"]
            if not th:
                empty[c] += 1
                continue
            # the man nearest the centre
            best = min(th, key=lambda l: math.hypot((l[2] + l[4]) / 2 - 320, (l[3] + l[5]) / 2 - 240))
            off = math.hypot((best[2] + best[4]) / 2 - 320, (best[3] + best[5]) / 2 - 240)
            h = best[5] - best[3]; w = best[4] - best[2]
            # nearest edge of his box to the centre (0 when the centre is on him)
            dx = max(best[2] - 320, 0, 320 - best[4]); dy = max(best[3] - 240, 0, 240 - best[5])
            edge = math.hypot(dx, dy)
            p = float(x.get("p") or 0.0)
            rows[c].append((off, edge, max(h, w), p, x.get("dep"), bool(x.get("report")), x.get("true") is not None, float(x.get("dog") or 0)))
for c in ("dark", "dim", "moonlit"):
    v = rows[c]
    print(f"\n{c}: close-ups {tot[c]}; no thief in the frame {empty[c]} ({empty[c] / max(1, tot[c]):.2f}); with a thief {len(v)}")
    off = np.array([a[0] for a in v]); p = np.array([a[3] for a in v]); size = np.array([a[2] for a in v]); edge = np.array([a[1] for a in v])
    print("   centre offset px 10/25/50/75/90/95%: " + " ".join(f"{q:.0f}" for q in np.quantile(off, [.1, .25, .5, .75, .9, .95])))
    for lo, hi in ((0, 50), (50, 100), (100, 150), (150, 200), (200, 260), (260, 999)):
        m = (off >= lo) & (off < hi)
        if m.sum():
            print(f"   offset {lo:3d}-{hi:3d} px: n {m.sum():5d} ({m.mean():.2f})  read as a person p>=0.6: {np.mean(p[m] >= 0.6):.2f}  p>=0.45: {np.mean(p[m] >= 0.45):.2f}  median p {np.median(p[m]):.2f}  median size {np.median(size[m]):.0f} px")
    for lo, hi in ((0, 1), (1, 60), (60, 120), (120, 151), (151, 200), (200, 999)):
        m = (edge >= lo) & (edge < hi)
        if m.sum():
            print(f"   nearest box edge {lo:3d}-{hi:3d} px from the centre: n {m.sum():5d} ({m.mean():.2f})  p>=0.6: {np.mean(p[m] >= 0.6):.2f}  p>=0.45: {np.mean(p[m] >= 0.45):.2f}")
