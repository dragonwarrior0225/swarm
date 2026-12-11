"""Far-deferred close-ups (night, v119 family): what the box was on, and whether that man was validly reported later.
  python far_defer.py DIR[,DIR...]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); n = 0; rows = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"]: continue
        n += 1
        got_t = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q.get("who"): got_t.setdefault(q["who"]["thief"], q["t"])
        seen = set()
        for x in r["reads"]:
            if not x.get("far_defer"): continue
            k = x.get("true")
            rng = math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1])
            if isinstance(k, int):
                kind = "thief inside" if x.get("inside") else "thief outside"
                first = (k not in seen); seen.add(k)
                if x.get("inside"):
                    already = k in got_t and got_t[k] < x["t"]
                    out = "already reported (would be a repeat)" if already else ("got later" if k in got_t else "MISSED")
                    C[("far-deferred thief inside", "first deferral" if first else "later deferral", out)] += 1
                    if first and not already:
                        rows.append((out, round(rng), x["p"], x.get("wide"), (round(got_t[k] - x["t"], 1) if k in got_t else None), r["threats"]))
            else:
                kind = str(k)
            C[("box on", kind)] += 1
            C[("box on", kind, "p>=0.75" if x["p"] >= 0.75 else "p<0.75")] += 1
print("night seeds", n)
for key in sorted(C, key=str): print("  ", key, C[key])
import statistics
late = [q[4] for q in rows if q[4] is not None]
print("first deferrals of a man not yet reported:", len(rows), "missed", sum(q[0] == "MISSED" for q in rows), "| delay to the valid report: median", statistics.median(late) if late else None)
for lo, hi in ((55, 65), (65, 75), (75, 200)):
    sub = [q for q in rows if lo <= q[1] < hi]
    print(f"   range {lo}-{hi} m: n {len(sub)} missed {sum(q[0] == 'MISSED' for q in sub)}")
for lo, hi in ((0.6, 0.7), (0.7, 0.85), (0.85, 1.01)):
    sub = [q for q in rows if lo <= q[2] < hi]
    print(f"   close-up p {lo}-{hi}: n {len(sub)} missed {sum(q[0] == 'MISSED' for q in sub)}")
