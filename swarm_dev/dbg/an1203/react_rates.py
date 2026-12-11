"""Miss rate of men by their way of reacting (funnel logs; seeds weighted to the natural mix: v100-clean seeds x7.5).
  python react_rates.py DIR"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1]
base = {}
for b in ("a100", "f5_v100", "f6_v100"):
    for f in glob.glob(f"c40/{b}/*.json"):
        base.setdefault(os.path.basename(f), f)
T = collections.defaultdict(lambda: [0.0, 0.0, 0, 0])
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    s = os.path.basename(f)
    r = json.load(open(f))
    if not r["threats"] or s not in base: continue
    b = json.load(open(base[s]))
    w = 1.0 if (b["missed"] + b["fa"]) > 0 else 7.5
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    n = "night" if r["night"] else "day"
    for k in range(r["threats"]):
        st = r["stages"].get(str(k), {})
        if sum(v for s2, v in st.items() if not s2.startswith("out:")) <= 0: continue
        h = r["hear"].get(str(k), {}); fh = h.get("first_hear") or {}
        if not fh: kind = "never heard it"
        else:
            rc = fh.get("reaction")
            kind = rc if rc != "run" else ("run: bolts on hearing" if fh.get("bolts") else "run: once seen")
        for key in ((n, kind), (n, "ALL")):
            e = T[key]; e[0] += w; e[2] += 1
            if k not in got: e[1] += w; e[3] += 1
print(D)
for key in sorted(T):
    e = T[key]
    print(f"   {key[0]:5s} {key[1]:24s} men {e[2]:4d} missed {e[3]:3d} | weighted share of men {100.0 * e[0] / T[(key[0], 'ALL')][0]:5.1f}%  weighted miss rate {100.0 * e[1] / e[0]:5.1f}%  share of the misses {100.0 * e[1] / T[(key[0], 'ALL')][1]:5.1f}%")
