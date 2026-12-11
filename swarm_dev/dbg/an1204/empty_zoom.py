"""Night close-ups of v100 that show no thief: was a thief standing where the track was (an aim miss), or nothing there?
Funnel logs (timeline of every man's true place each second).   python empty_zoom.py [DIRS]"""
import json, glob, os, sys, collections, math
import numpy as np
os.chdir("/root/swarm_dev")
DIRS = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
lux = json.load(open("c40/moon_lux.json"))
def lc(s):
    v = lux[s][0]
    return "dark" if v < 0.0111 else "dim" if v < 0.0226 else "moonlit"
C = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list); nseed = collections.Counter()
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        s = os.path.basename(f)[:-5]
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("night") or not r.get("threats") or "timeline" not in r or s not in lux:
            continue
        c = lc(s); nseed[c] += 1
        tl = r["timeline"]; T = np.array([row[0] for row in tl])
        for x in r["reads"]:
            if "labs" not in x or x.get("t") is None:
                continue
            th = [l for l in x["labs"] if l[0] == "thief"]
            row = tl[int(np.argmin(np.abs(T - x["t"])))]
            men = [(k, m) for k, m in enumerate(row[2:]) if m is not None]
            xy = np.array(x.get("wide_xy") or x.get("xy") or [np.nan, np.nan], dtype=float)
            dn = min((math.hypot(m[0] - xy[0], m[1] - xy[1]) for k, m in men), default=None)
            others = [l[0] for l in x["labs"] if l[0] != "thief"]
            if th:
                C[c]["thief in the close-up"] += 1
                continue
            kind = "no thief in the close-up; "
            if dn is None:
                kind += "no man on site then"
            elif dn < 3:
                kind += "a thief within 3 m of the track"
            elif dn < 8:
                kind += "a thief 3-8 m from the track"
            elif dn < 20:
                kind += "a thief 8-20 m away"
            else:
                kind += "nearest thief > 20 m"
            C[c][kind] += 1
            C[c]["   ... other things in that close-up: " + (",".join(sorted(set(others))) or "nothing labelled")] += 1
            if dn is not None and dn < 3:
                d = x.get("drone") or [np.nan, np.nan]
                ex[c].append((s[:8], x["t"], round(dn, 1), round(float(x.get("wide") or 0), 2), round(float(x.get("p") or 0), 2), round(float(x.get("dog") or 0), 2),
                              round(math.hypot(xy[0] - d[0], xy[1] - d[1]), 0), x.get("dep"), bool(x.get("far")), x.get("zooms")))
for c in ("dark", "dim", "moonlit"):
    n = sum(v for k, v in C[c].items() if not k.startswith("   "))
    print(f"\n{c}: {nseed[c]} funnel seeds, {n} close-ups")
    for k, v in sorted(C[c].items(), key=lambda kv: (kv[0].startswith("   "), -kv[1])):
        print(f"   {v:5d} ({v / max(1, n):.2f})  {k}")
    print("   examples of 'a thief within 3 m' (seed, t, metres, wide score, close-up person p, dog, range, dep, far, zooms):")
    for e in ex[c][:14]:
        print("     ", e)
