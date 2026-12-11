"""Report verdicts by the range of the close-up: python3 dbg/an1209d/rep_range.py DIR [DIR..]"""
import json, glob, sys, os, math, collections
bins = [0, 15, 25, 35, 50, 70, 100, 400]
for d in sys.argv[1:]:
    tab = collections.defaultdict(collections.Counter); n = 0
    whyt = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or "reads" not in j: continue
        n += 1; k = 0
        for r in j["reads"]:
            if not r.get("report"): continue
            if k >= len(j["truth_reports"]): break
            if r.get("by"): k += 1; continue
            t = j["truth_reports"][k]; k += 1
            dr, xy = r.get("drone"), r.get("xy")
            if not dr or not xy: continue
            rg = math.hypot(dr[0] - xy[0], dr[1] - xy[1])
            b = max(i for i, e in enumerate(bins) if rg >= e)
            tab[b][t["verdict"]] += 1
            if t["verdict"] != "valid": whyt[b][(t["verdict"], r.get("why"))] += 1
    print(d, "flights", n)
    for b in sorted(tab):
        c = tab[b]; tot = sum(c.values()); bad = tot - c["valid"]
        print(f"  {bins[b]:3d}-{bins[b+1]:3d} m: reports {tot:4d} bad {bad:3d} ({100*bad/tot:4.1f} %) {dict(c)}  {dict(whyt[b])}")
