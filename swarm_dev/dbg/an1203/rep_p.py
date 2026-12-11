"""Night report reads by close-up score band: valid vs false alarm (matched by time), per agent set.
  python3 rep_p.py DIR [DIR...]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
bands = [(0.0, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 1.01)]
for group in sys.argv[1:]:
    dirs = group.split("+")
    st = collections.defaultdict(collections.Counter)
    seeds = 0
    for d in dirs:
        for f in glob.glob(f"c40/{d}/*.json"):
            r = json.load(open(f))
            if not r["night"]: continue
            seeds += 1
            reps = [x for x in r["reads"] if isinstance(x, dict) and x.get("report")]
            tr = list(r["truth_reports"])
            for x in reps:
                # the judged report closest after the read
                m = min(tr, key=lambda q: abs(q["t"] - x["t"] - 0.1), default=None)
                if m is None or abs(m["t"] - x["t"]) > 3: v = "?"
                else: v = m["verdict"]; tr.remove(m)
                p = x.get("fused", x.get("p", 0))
                b = next(bb for bb in bands if bb[0] <= p < bb[1])
                st[b][v] += 1
    print(group, "night seeds", seeds)
    for b in bands:
        c = st[b]; tot = sum(c.values())
        print(f"   p {b[0]:.1f}-{b[1]:.1f}: reports {tot:4d}  valid {c['valid']:4d}  " + " ".join(f"{k} {v}" for k, v in c.items() if k != "valid"))
