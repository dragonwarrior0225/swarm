"""Rank candidate moving lines from geometry-probe runs (dbg/collect_probe_r.py, c40/pr2_TAG/*.json).

For every thief who was inside during the flight: was he DETECTABLE in at least 2 frames before he first heard the drone
(class A), only after (B), or never (C).  A frame makes him detectable when he is in the frame, inside the fence, at least
6 px across his narrow side and at least MIN_H px tall in that frame's camera:
   thermal >= TH (default 20: v100's thermal net finds 79 % at 20-30 px, 92-100 % above; 14 with the newer thermal_h net)
   wide colour by day >= WD (default 20), by night >= WN (default 25: night colour net 69 % at 20-40 px)
Also: the share whose first two detectable frames came from at least 60 m away (a stand-off sighting), coverage, landings.
  python viz/probe_lines.py [TH=20] [WD=20] [WN=25] DIR [DIR ...]      (first DIR is the baseline for paired differences)"""
import json, glob, os, sys, math, collections

opts = dict(TH=20.0, WD=20.0, WN=25.0, K=2.0)   # K: frames needed before he hears
dirs = []
for a in sys.argv[1:]:
    if "=" in a and a.split("=")[0] in opts:
        opts[a.split("=")[0]] = float(a.split("=")[1])
    else:
        dirs.append(a)


def load(d):
    out = {}
    for f in glob.glob(f"/root/swarm_dev/{d}/*.json"):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if "rows" not in r:
            continue
        night = bool(r["night"]); men = {}
        for n, rows in enumerate(r["rows"]):
            ins = [x for x in rows if x[10]]
            if not ins:
                continue

            def ok(x):
                wide = len(x) > 13 and x[13]
                need = (opts["WN"] if night else opts["WD"]) if wide else opts["TH"]
                return x[2] and x[3] >= 6 and x[5] >= need
            good = [x for x in ins if ok(x)]
            heard = [x for x in ins if x[7]]
            t_h = heard[0][0] if heard else None
            before = [x for x in good if t_h is None or x[0] < t_h]
            cls = "A" if len(before) >= opts["K"] else "B" if len(good) >= 2 else "C"
            far = len([x for x in before if x[1] >= 60.0]) >= 2
            men[n] = (cls, far, r["men"][n]["reaction"], bool(r["men"][n]["bolts"]), before[1][1] if len(before) >= 2 else None)
        out[os.path.basename(f)] = dict(night=night, men=men, cov=r["coverage"], t_home=r["t_home"], end=r["end"], landed=r["landed"],
                                        t_end=r["t_end"], route=r["route_m"])
    return out


R = [load(d) for d in dirs]
print(f"detectable = thermal >= {opts['TH']:.0f} px, wide day >= {opts['WD']:.0f} px, wide night >= {opts['WN']:.0f} px tall; >= 2 frames")
for night in (False, True):
    rows = []
    for d, RR in zip(dirs, R):
        S = sorted(s for s in RR if RR[s]["night"] == night)
        if not S:
            continue
        c = collections.Counter(m[0] for s in S for m in RR[s]["men"].values()); n = sum(c.values()) or 1
        far = sum(1 for s in S for m in RR[s]["men"].values() if m[1])
        run = [m for s in S for m in RR[s]["men"].values() if m[2] == "run"]
        runA = sum(1 for m in run if m[0] == "A")
        cov = sorted(RR[s]["cov"] for s in S); th = sorted(RR[s]["t_end"] for s in S)
        line = (f"  {d.replace('c40/pr2_', ''):18s} seeds {len(S):3d} men {n:3d} | seen first {100*c['A']/n:5.1f}% | only after {100*c['B']/n:5.1f}% | never {100*c['C']/n:5.1f}%"
                f" | first seen from >=60 m {100*far/n:5.1f}% | runners seen first {runA}/{len(run)}"
                f" | coverage mean {sum(cov)/len(cov):.3f} min {cov[0]:.3f} | end median {th[len(th)//2]:.0f} s | landed {sum(RR[s]['landed'] for s in S)}/{len(S)}")
        # paired vs the first dir of the same day/night kind
        base = next((RB for dB, RB in zip(dirs, R) if any(RB[s]["night"] == night for s in RB)), None)
        if base is not None and base is not RR:
            com = [s for s in S if s in base]
            diffs = []
            for s in com:
                a, b = base[s]["men"], RR[s]["men"]
                diffs.append(sum(b[k][0] == "A" for k in b) - sum(a[k][0] == "A" for k in a))
            if len(diffs) > 1:
                m = sum(diffs) / len(diffs); sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / (len(diffs) - 1)); se = sd / math.sqrt(len(diffs))
                line += f" | vs baseline {sum(diffs):+d} men on {len(com)} seeds (z {m / se if se else 0:+.1f})"
        rows.append(line)
    if rows:
        print("NIGHT" if night else "DAY")
        print("\n".join(rows))
