"""Identity mistakes with the full timeline (funnel logs): repeats and wrong holds, by scenario.
  python3 ident2.py [DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"

def pos(r, k, t):
    """man k's timeline row nearest time t (or None)."""
    best = None
    for row in r["timeline"]:
        if len(row) > 2 + k and row[2 + k] is not None:
            if best is None or abs(row[0] - t) < abs(best[0] - t): best = (row[0], row[2 + k], row[1])
    return best

rep_rows = []; hold_rows = []
nseeds = 0
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); nseeds += 1
    night = r["night"]
    reps = r["truth_reports"]
    first = {}
    for q in reps:
        if q["verdict"] == "valid" and q["who"]: first[q["who"]["thief"]] = q
    # repeats: which man, his first report, movement in between
    for q in reps:
        if q["verdict"] != "repeat": continue
        hit = q["hit"]; k = int(hit.split(",")[1].strip(" )")) if "thief" in hit else None
        if k is None or k not in first: continue
        q0 = first[k]; a = pos(r, k, q0["t"]); b = pos(r, k, q["t"])
        if not a or not b: continue
        move = math.hypot(a[1][0] - b[1][0], a[1][1] - b[1][1])
        rng0 = math.hypot(a[1][0] - q0["drone"][0], a[1][1] - q0["drone"][1])
        rng1 = math.hypot(b[1][0] - q["drone"][0], b[1][1] - q["drone"][1])
        # states in between
        st = collections.Counter()
        for row in r["timeline"]:
            if q0["t"] <= row[0] <= q["t"] and len(row) > 2 + k and row[2 + k]:
                st[row[2 + k][5] or row[2 + k][2]] += 1
        # was the man inside the same wide frame as another man between?
        rep_rows.append(dict(night=night, dt=q["t"] - q0["t"], move=move, rng0=rng0, rng1=rng1, crew=r["threats"],
                             states=dict(st.most_common(3)), seed=r["seed"], k=k))
    # wrong holds: reads of an unreported man (true == k, inside) decided as ledger man `who` (int)
    got = set(first)
    for x in r["reads"]:
        k = x.get("true")
        if not isinstance(k, int) or not x.get("inside"): continue
        if k in got and first[k]["t"] <= x["t"]: continue          # already reported: a right hold
        if not isinstance(x.get("who"), int): continue
        # who is ledger man `who` in truth?  the who-th valid/any report in order
        made = [q for q in reps if q["t"] <= x["t"]]
        led = made[x["who"]] if x["who"] < len(made) else None
        j = led["who"]["thief"] if led and led.get("who") else None
        if j is None or j == k: continue
        a = pos(r, k, x["t"]); b = pos(r, j, x["t"])
        if not a or not b: continue
        sep = math.hypot(a[1][0] - b[1][0], a[1][1] - b[1][1])
        both_in_image = sum(1 for l in x.get("labs", []) if l[0] == "thief") >= 2
        covis = sum(1 for w in r["wide"] if abs(w["t"] - x["t"]) <= 20 and {m[0] for m in w["men"]} >= {k, j})
        hold_rows.append(dict(night=night, sep=sep, since=x["t"] - led["t"], both=both_in_image, covis=covis, why=x.get("why") or x.get("how"),
                              missed=k not in got, seed=r["seed"], k=k, j=j, p=x.get("p"), keys=None))
print("seeds", nseeds)
def tab(rows, key, cuts, label):
    print(label)
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        sel = [x for x in rows if lo <= x[key] < hi]
        print(f"   {key} {lo:5.0f}-{hi:5.0f}: {len(sel):4d}")
for night in (False, True):
    R = [x for x in rep_rows if x["night"] == night]
    print("==== NIGHT" if night else "==== DAY", "repeats", len(R))
    tab(R, "dt", [0, 5, 15, 30, 60, 120, 400], "  time since his first report (s)")
    tab(R, "move", [0, 2, 5, 10, 20, 40, 400], "  he moved (m)")
    tab(R, "rng0", [0, 25, 40, 55, 400], "  range of the first report (m)")
    tab(R, "rng1", [0, 25, 40, 55, 400], "  range of the repeat (m)")
    print("  crew", collections.Counter(x["crew"] for x in R))
    st = collections.Counter()
    for x in R:
        for s in x["states"]: st[s] += 1
    print("  states between", st.most_common(8))
    H = [x for x in hold_rows if x["night"] == night]
    Hm = [x for x in H if x["missed"]]
    print("  wrong-hold decisions", len(H), "of men finally missed", len(Hm), "distinct missed men", len({(x["seed"], x["k"]) for x in Hm}))
    tab(Hm, "sep", [0, 2, 4, 8, 15, 30, 400], "  the two men were apart (m) at the decision")
    tab(Hm, "since", [0, 3, 10, 30, 60, 400], "  time since the other man's report (s)")
    print("  both in the close-up image", sum(x["both"] for x in Hm), " co-visible in a wide frame within 20 s", sum(1 for x in Hm if x["covis"] > 0))
json.dump(dict(rep=rep_rows, hold=hold_rows), open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/ident2_rows.json", "w"), default=str)
