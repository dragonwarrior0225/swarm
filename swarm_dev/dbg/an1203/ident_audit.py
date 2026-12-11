"""Identity decisions of v100 on all logged theft seeds: every confirmed close-up of a man inside (p >= thr, a read with
'why'), whether the agent called him new (report) or a reported man, against the truth.  By rule ('why') and day/night."""
import json, glob, os, collections
os.chdir("/root/swarm_dev")
seen = set()
T = collections.defaultdict(collections.Counter)
rep_gap = {True: [], False: []}
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        night = r["night"]
        reported = {}        # true man -> ledger index (the order of valid reports ~ ledger order)
        ledger = []          # ledger index -> true identity of the report
        for x in r["reads"]:
            if "why" not in x: continue
            true = x.get("true")
            if x.get("report"):
                if isinstance(true, int) and true in ledger:
                    T[(night, x["why"])]["REPEAT (new, but already reported)"] += 1
                    k0 = ledger.index(true)
                else:
                    T[(night, x["why"])]["new: right" if isinstance(true, int) else f"new: on {true}"] += 1
                ledger.append(true if isinstance(true, int) else ("x", len(ledger)))
            elif isinstance(x.get("who"), int):
                k = x["who"]
                held_as = ledger[k] if k < len(ledger) else None
                if not isinstance(true, int): T[(night, x["why"])]["held: on " + str(true)] += 1
                elif held_as == true: T[(night, x["why"])]["held: right"] += 1
                elif true in ledger: T[(night, x["why"])]["held: wrong man, but he is reported"] += 1
                else: T[(night, x["why"])]["HELD WRONG (an unreported man)"] += 1
            elif x.get("who") == "unsure" or x.get("unsure"):
                T[(night, x["why"])]["unsure"] += 1
for night in (False, True):
    print("NIGHT" if night else "DAY")
    keys = sorted({k for (n, w), c in T.items() if n == night for k in c})
    whys = sorted({w for (n, w) in T if n == night}, key=lambda w: -sum(T[(night, w)].values()))
    print(f"   {'rule':16s}" + "".join(k[:14].rjust(16) for k in keys))
    for w in whys:
        print(f"   {w:16s}" + "".join(str(T[(night, w)][k]).rjust(16) for k in keys))
