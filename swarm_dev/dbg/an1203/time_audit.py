"""v100 reports by patrol time: valid new men, repeats, other false alarms; and when a re-encounter of a reported man
was decided (time since his report).  All logged theft seeds."""
import json, glob, os, collections
os.chdir("/root/swarm_dev")
seen = set()
B = [(0, 60), (60, 120), (120, 180), (180, 240), (240, 300), (300, 400)]
T = {True: collections.defaultdict(collections.Counter), False: collections.defaultdict(collections.Counter)}
G = {True: collections.defaultdict(collections.Counter), False: collections.defaultdict(collections.Counter)}
GB = [(0, 10), (10, 30), (30, 60), (60, 120), (120, 400)]
ends = {True: [], False: []}
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        n = r["night"]
        first = {}
        for q in r["truth_reports"]:
            b = next(bb for bb in B if bb[0] <= q["t"] < bb[1])
            T[n][b][q["verdict"]] += 1
            who = q["who"]["thief"] if q["who"] else None
            if q["verdict"] == "valid": first[who] = q["t"]
            elif q["verdict"] == "repeat" and who in first:
                g = q["t"] - first[who]
                G[n][next(bb for bb in GB if bb[0] <= g < bb[1])]["repeat"] += 1
        ledger = []
        for x in r["reads"]:
            if "why" not in x: continue
            true = x.get("true")
            if x.get("report"):
                ledger.append((true, x["t"]))
            elif isinstance(x.get("who"), int) and x["who"] < len(ledger) and isinstance(true, int):
                rep_true, t0 = ledger[x["who"]]
                g = x["t"] - t0
                gb = next(bb for bb in GB if bb[0] <= g < bb[1])
                G[n][gb]["held right" if rep_true == true else ("held WRONG" if true not in [l[0] for l in ledger] else "held other reported")] += 1
        if r["reads"]: ends[n].append(max(x["t"] for x in r["reads"]))
for n in (False, True):
    print("NIGHT" if n else "DAY", "reports by patrol time")
    for b in B:
        c = T[n][b]
        print(f"   {b[0]:3d}-{b[1]:3d} s: valid {c['valid']:4d}  repeat {c['repeat']:3d}  other FA {sum(v for k, v in c.items() if k not in ('valid', 'repeat')):3d}")
    print("   decisions on a man near a reported one, by time since that report:")
    for gb in GB:
        c = G[n][gb]
        print(f"   {gb[0]:3d}-{gb[1]:3d} s: held right {c['held right']:4d}  held WRONG (unreported mate) {c['held WRONG']:3d}  repeat {c['repeat']:3d}")
