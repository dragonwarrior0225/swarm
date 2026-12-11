"""v124 (wind-aware sweeps, night) vs v100 on paired night theft seeds: mistakes per set, still-air identity check,
heard-first rates (v124 hearing logs vs h5_v100), miss causes.  python3 cmp124.py [TAG]"""
import json, glob, os, sys, collections, math
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
os.chdir("/root/swarm_dev")
from causes_split import cause
tag = sys.argv[1] if len(sys.argv) > 1 else "v124"
pairs = [("f5_v100", f"f5_{tag}n"), ("f6_v100", f"f6_{tag}"), ("a100", f"a{tag[1:]}n")]
def mistakes(r):
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    miss = [int(k) for k, st in r["stages"].items() if int(k) not in got and sum(c for s2, c in st.items() if not s2.startswith("out:")) > 0]
    fa = [v for v in r["verdicts"] if v != "valid"]
    return miss, fa
tot = collections.Counter(); diffs = []; causes = {"v100": collections.Counter(), tag: collections.Counter()}
still_same = still_diff = 0; routes = collections.Counter()
for a, b in pairs:
    n = da = db = 0
    for f in glob.glob(f"c40/{b}/*.json"):
        s = os.path.basename(f)
        fa_ = f"c40/{a}/{s}"
        if not os.path.exists(fa_): continue
        rb, ra = json.load(open(f)), json.load(open(fa_))
        if not rb["night"] or rb["threats"] == 0: continue
        ma, fa1 = mistakes(ra); mb, fb1 = mistakes(rb)
        xa, xb = len(ma) + len(fa1), len(mb) + len(fb1)
        windy = rb.get("wroute") is not None or rb.get("wroute2") is not None
        if not windy:
            if ra["verdicts"] == rb["verdicts"] and len(ra["reads"]) == len(rb["reads"]): still_same += 1
            else: still_diff += 1
        routes["re-planned" if windy else "kept"] += 1
        n += 1; da += xa; db += xb; diffs.append(xb - xa)
        for tg, r, m, fl in (("v100", ra, ma, fa1), (tag, rb, mb, fb1)):
            for k in m: causes[tg]["miss: " + cause(r, k)] += 1
            for v in fl: causes[tg]["FA: " + v] += 1
    tot["n"] += n; tot["a"] += da; tot["b"] += db
    print(f"{b:12s} seeds {n:4d}  v100 {da:4d}  {tag} {db:4d}  diff {db - da:+4d}")
n = len(diffs)
if n > 1:
    mu = sum(diffs) / n; var = sum((d - mu) ** 2 for d in diffs) / (n - 1)
    print(f"ALL seeds {n}  v100 {tot['a']}  {tag} {tot['b']}  diff {tot['b'] - tot['a']:+d}  se {math.sqrt(var * n):.1f}  per 100 {100 * mu:+.2f}")
print("routes:", dict(routes), " still-air seeds identical to v100:", still_same, "differ:", still_diff)
keys = sorted(set(causes["v100"]) | set(causes[tag]))
print("causes v100/" + tag + ": " + "  ".join(f"{k} {causes['v100'][k]}/{causes[tag][k]}" for k in keys))
# hearing: heard-first share by phase (v124 logs; v100 from h5_v100 on the same f5 seeds when present)
def hearstats(files):
    c = collections.Counter()
    for f in files:
        r = json.load(open(f))
        if not r.get("night") or "hear" not in r: continue
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for k, h in r["hear"].items():
            fh = h["first_hear"]
            if fh is None: continue
            ph = "early" if fh["t"] < 180 else "late"
            c[ph] += 1
            if not fh["seen_before"]:
                c[ph + " hf"] += 1
                if int(k) not in got: c[ph + " hf missed"] += 1
    return c
hb = glob.glob(f"c40/f5_{tag}n/*.json"); common = [f for f in hb if os.path.exists(f"c40/h5_v100/{os.path.basename(f)}")]
if common:
    ca = hearstats([f"c40/h5_v100/{os.path.basename(f)}" for f in common]); cb = hearstats(common)
    print(f"hearing on {len(common)} f5 seeds (v100 -> {tag}):", {k: f"{ca[k]}->{cb[k]}" for k in ("early", "early hf", "early hf missed", "late", "late hf", "late hf missed")})
allh = hearstats(glob.glob(f"c40/f5_{tag}n/*.json") + glob.glob(f"c40/f6_{tag}/*.json") + glob.glob(f"c40/a{tag[1:]}n/*.json"))
print(f"hearing, all {tag} night seeds:", dict(allh))
