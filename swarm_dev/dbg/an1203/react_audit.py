"""Night men by reaction and whether they heard the drone before any picture showed them: missed share and causes
(v129 logs = v100 code; 'hear' story per man)."""
import json, glob, os, sys, collections
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
os.chdir("/root/swarm_dev")
from causes_split import cause
T = collections.defaultdict(lambda: [0, 0, collections.Counter()])
for d in sys.argv[1:]:
    for f in glob.glob(f"c40/{d}/*.json"):
        r = json.load(open(f))
        if r["threats"] == 0 or not r.get("hear"): continue
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for k, st in r["stages"].items():
            inside_s = sum(c for s2, c in st.items() if not s2.startswith("out:"))
            h = r["hear"].get(k) or {}
            fh = h.get("first_hear")
            if fh is None: key = ("never heard", "-")
            else:
                rx = fh["reaction"]
                if rx == "run": rx = "run (bolts)" if fh.get("bolts") else "run (waits to be seen)"
                key = ("heard FIRST" if not fh["seen_before"] else "seen first", rx)
            T[key][0] += 1
            if int(k) not in got:
                T[key][1] += 1
                T[key][2]["never inside" if inside_s == 0 else cause(r, int(k))] += 1
tot = sum(v[0] for v in T.values()); miss = sum(v[1] for v in T.values())
print(f"men {tot} missed {miss} ({100 * miss / tot:.1f}%)")
for key in sorted(T, key=lambda k: -T[k][1]):
    n, m, c = T[key]
    print(f"  {key[0]:12s} {key[1]:24s} men {n:4d} ({100 * n / tot:4.1f}%)  missed {m:3d} ({100 * m / max(1, n):4.1f}%)  " + ", ".join(f"{a} {b}" for a, b in c.most_common(5)))
