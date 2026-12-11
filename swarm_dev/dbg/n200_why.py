"""For every repeat / wrong report of a collect200 run: what the patrol's own tracks said at that moment.
  python dbg/n200_why.py DIR"""
import glob, json, math, os, sys
D = sys.argv[1]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


for f in sorted(glob.glob(os.path.join(D, "*.json"))):
    r = json.load(open(f))
    if not r.get("fa"):
        continue
    tfm = {x["fid"]: x for x in r["tframes"]}
    frames = r["nframes"]
    # replay: per track, the list of (t, xy, class, score, what it truly was)
    hist = {}
    for k, nf in enumerate(frames):
        labs = (tfm.get(k + 1) or {}).get("labs", [])
        for d in nf["dets"]:
            tid = d[9]
            best = max(((iou(d[2:6], lab[2:6]), lab) for lab in labs), default=(0.0, None), key=lambda z: z[0])
            truth = "clutter" if best[0] < 0.3 else f"{best[1][0]}{best[1][1]}"
            hist.setdefault(tid, []).append((nf["t"], d[6], d[7], d[0], d[1], truth, d[8]))
    reports = [x for x in r["nlog"] if x["what"] == "report"]
    print("==", r["seed"][:10], "threats", r["threats"], r["verdicts"])
    for x in r["nlog"]:
        if x["what"] != "report":
            print("    log", x)
    for n, x in enumerate(reports):
        tr = r["truth_reports"][n] if n < len(r["truth_reports"]) else None
        verdict = tr["verdict"] if tr else "?"
        print(f"  report t={x['t']} track {x['id']} {verdict} hit={tr['hit'] if tr else None} at {x['xy']} r={x['r']} stage={x['stage']}")
        if verdict == "valid":
            continue
        own = hist.get(x["id"], [])
        print("     this track's detections:", [(h[0], h[5], round(h[4], 2)) for h in own if h[0] <= x["t"]][-6:])
        for y in reports[:n]:
            # where was that earlier reported track at this time
            past = [h for h in hist.get(y["id"], []) if h[0] <= x["t"]]
            if not past:
                continue
            last = past[-1]
            d = math.hypot(last[1] - x["xy"][0], last[2] - x["xy"][1])
            print(f"     earlier reported track {y['id']} (reported {y['t']}): last seen {last[0]} (dt {x['t'] - last[0]:.1f}) at ({last[1]}, {last[2]}) d={d:.1f} as {last[5]} s={last[4]:.2f} cls={last[3]};"
                  f" its last 5: {[(h[0], h[5], round(h[4], 2)) for h in past[-5:]]}")
