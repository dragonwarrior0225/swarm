"""Missed share by the time a man stepped inside the fence (logged v100 patrols with a 1 Hz timeline).
  python late_in.py DIRS [CLEAN_WEIGHT]     (fn_v100 holds all mistake seeds + a 1-in-7.5 sample of clean ones)"""
import json, glob, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
CW = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
lux = json.load(open("c40/moon_lux.json"))
tab = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])      # (class, bucket) -> [men, missed, never zoomed, raw men]
for D in sys.argv[1].split(","):
    for fn in sorted(glob.glob(f"c40/{D}/*.json")):
        try:
            r = json.load(open(fn))
        except Exception:
            continue
        if not r.get("threats") or "timeline" not in r or len(r["timeline"]) < 30:
            continue
        s = os.path.basename(fn)[:-5]
        w = 1.0 if (r["missed"] + r["fa"]) > 0 else CW
        tl = r["timeline"]
        cls = "day" if not r["night"] else ("dark" if lux.get(s, [1])[0] < 0.0111 else "dim" if lux.get(s, [1])[0] < 0.0226 else "moonlit")
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        zoomed = {x.get("true") for x in r["reads"] if isinstance(x.get("true"), int)}
        for k in range(int(r["threats"])):
            ins = [row[0] for row in tl if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins:
                b = "never inside in log"
            else:
                t_in = ins[0]
                b = "0-30" if t_in < 30 else "30-90" if t_in < 90 else "90-150" if t_in < 150 else "150-200" if t_in < 200 else "200+"
            for c in (cls, "ALL night" if r["night"] else "day"):
                if c == "day" and cls == "day" and c is not cls:
                    pass
                e = tab[(c, b)]
                e[0] += w; e[1] += w * (k not in got); e[2] += w * (k not in got and k not in zoomed); e[3] += 1
            if cls == "day":
                pass
order = ["0-30", "30-90", "90-150", "150-200", "200+", "never inside in log"]
for c in ("day", "moonlit", "dim", "dark", "ALL night"):
    print(c)
    tot = sum(tab[(c, b)][0] for b in order) or 1
    totm = sum(tab[(c, b)][1] for b in order) or 1
    for b in order:
        e = tab[(c, b)]
        if e[3] == 0:
            continue
        if c == "day":
            e = [v / 2 for v in e[:3]] + [e[3] / 2]           # day rows were added twice (cls and the day group)
        print(f"   stepped in at {b:20s} men {e[0]:7.1f} ({e[0] / (tot / (2 if c == 'day' else 1)):5.1%})  missed {e[1]:6.1f} = {e[1] / max(e[0], 1e-9):5.1%} of them"
              f"  ({e[1] / (totm / (2 if c == 'day' else 1)):5.1%} of all missed)   never zoomed {e[2]:6.1f}   raw men {e[3]:.0f}")
