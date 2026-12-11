"""v100: by the range the first (valid) report of a man was made from: how often he was later reported AGAIN (repeat),
and how often the report itself was a false alarm.  Day / night."""
import json, glob, os, collections, math
os.chdir("/root/swarm_dev")
seen = set(); B = [(0, 20), (20, 30), (30, 40), (40, 55), (55, 999)]
T = {True: collections.defaultdict(collections.Counter), False: collections.defaultdict(collections.Counter)}
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        n = r["night"]
        reps = [x for x in r["reads"] if x.get("report")]
        firsts = {}
        for x in reps:
            rng = math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1])
            b = next(bb for bb in B if bb[0] <= rng < bb[1])
            true = x.get("true")
            if not isinstance(true, int): T[n][b]["FA (bad box / not a man)"] += 1; continue
            if x.get("inside") is False: T[n][b]["FA (outside)"] += 1; continue
            if true in firsts:
                T[n][firsts[true]]["later repeated"] += 1
            else:
                firsts[true] = b; T[n][b]["valid first reports"] += 1
for n in (False, True):
    print("NIGHT" if n else "DAY")
    for b in B:
        c = T[n][b]; v = c["valid first reports"]
        print(f"   report range {b[0]:3d}-{b[1]:3d} m: valid first {v:4d}   later repeated {c['later repeated']:3d} ({100 * c['later repeated'] / max(1, v):4.1f}%)   "
              f"bad box / not a man {c['FA (bad box / not a man)']:3d}   outside {c['FA (outside)']:2d}")
