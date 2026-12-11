"""Close-ups the agent confirmed (p >= thr) but did not report: partial / deferred (fence) / unsure / held.  Would a
report with the close-up's box have been valid (IoU >= 0.5 with a thief inside, not yet reported)?
  python3 veto_audit.py [DIR,DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
dirs = (sys.argv[1] if len(sys.argv) > 1 else "fn_v100").split(",")
def iou(p, q):
    w = max(0, min(p[2], q[2]) - max(p[0], q[0])); h = max(0, min(p[3], q[3]) - max(p[1], q[1]))
    u = (p[2]-p[0])*(p[3]-p[1]) + (q[2]-q[0])*(q[3]-q[1]) - w*h
    return w*h/u if u > 0 else 0
C = collections.defaultdict(collections.Counter); RAW = collections.defaultdict(collections.Counter); NS = collections.Counter()
W_CLEAN = float(os.environ.get('W_CLEAN', 7.5))
for D in dirs:
  for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); night = r["night"]
    wgt = 1.0 if (r["missed"] + r["fa"]) > 0 else W_CLEAN
    NS[(night, wgt > 1)] += 1
    rep_t = {}
    for q in r["truth_reports"]:
        if q["verdict"] == "valid" and q["who"]: rep_t.setdefault(q["who"]["thief"], q["t"])
    for x in r["reads"]:
        if "labs" not in x or not x.get("box"): continue
        kind = ("partial" if x.get("partial") else "deferred" if x.get("deferred") else "unsure" if x.get("unsure") else
                "far_defer" if x.get("far_defer") else "report" if x.get("report") else "held" if isinstance(x.get("who"), int) else None)
        if kind is None: continue
        m = max(((iou(x["box"], l[2:6]), l) for l in x["labs"]), default=(0, None), key=lambda z: z[0])
        if m[1] is None or m[0] < 0.1: v = "nothing under the box"
        elif m[1][0] != "thief": v = "a " + m[1][0]
        elif m[0] < 0.5: v = "bad box on a thief (IoU<0.5)"
        elif not m[1][6]: v = "thief outside"
        elif m[1][1] in rep_t and rep_t[m[1][1]] < x["t"] - 0.3: v = "thief already reported"
        else: v = "WOULD BE VALID" if kind != "report" else "valid"
        C[(night, kind)][v] += wgt
        RAW[(night, kind)][(v, wgt > 1)] += 1
        if kind in ("partial", "deferred", "unsure", "far_defer") and v == "WOULD BE VALID":
            # was he reported later anyway?
            C[(night, kind)]["  ... of those, he was reported later"] += int(m[1][1] in rep_t)
            C[(night, kind)]["  ... of those, he was finally missed"] += int(m[1][1] not in rep_t)
for (night, kind), c in sorted(C.items()):
    print("NIGHT" if night else "DAY  ", f"{kind:10s}", {k: round(v, 1) for k, v in c.items()})
    print("        raw (verdict, in a clean seed):", dict(RAW[(night, kind)]))
print("seeds (night, clean):", dict(NS))
