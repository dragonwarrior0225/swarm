"""Same-man calls (holds) and reports by the range of the close-up: python3 dbg/an1209d/hold_range.py DIR [DIR..]"""
import json, glob, os, sys, collections, math
bins = [0, 20, 30, 40, 50, 65, 80, 400]
H = collections.defaultdict(collections.Counter); R = collections.defaultdict(collections.Counter)
W = collections.defaultdict(collections.Counter)
n = 0
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or not j.get("reads") or not any("true" in r for r in j["reads"]): continue
        reps = [r for r in j["reads"] if r.get("report")]
        if len(reps) != len(j["truth_reports"]): continue
        n += 1; men = []
        for r in j["reads"]:
            dr, xy = r.get("drone"), r.get("xy")
            rg = math.hypot(dr[0] - xy[0], dr[1] - xy[1]) if dr and xy else -1
            b = max(i for i, e in enumerate(bins) if rg >= e) if rg >= 0 else -1
            w, tm = r.get("who"), r.get("true")
            if isinstance(w, int) and w < len(men) and not r.get("by"):
                mt = men[w]
                if tm is None: k = "not a thief"
                elif mt[0] == tm: k = "right"
                elif mt[1] != "valid": k = "WRONG (ledger man from a bad report)"
                else: k = "WRONG (a mate)"
                H[b][k] += 1; W[r.get("why")][k] += 1
            if r.get("report"):
                v = j["truth_reports"][len(men)]
                men.append((tm, v["verdict"]))
                R[b][v["verdict"]] += 1
print("flights", n)
print("holds by ground range of the close-up")
for b in sorted(H):
    c = H[b]; tot = sum(c.values()); wr = tot - c["right"]
    print(f"  {bins[b] if b >= 0 else -1:3d}+ m: holds {tot:5d} wrong {wr:4d} ({100 * wr / tot:4.1f} %) {dict(c)}")
print("holds by rule")
for k, c in sorted(W.items(), key=lambda kv: -sum(kv[1].values())):
    tot = sum(c.values()); print(f"  {str(k):22s} {tot:5d} wrong {tot - c['right']:4d}  {dict(c)}")
print("reports by ground range")
for b in sorted(R):
    c = R[b]; tot = sum(c.values())
    print(f"  {bins[b] if b >= 0 else -1:3d}+ m: reports {tot:5d} bad {tot - c['valid']:3d} {dict(c)}")
