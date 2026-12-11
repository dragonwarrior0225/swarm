"""Hold decisions (a confirmed close-up taken for reported man k): was another LIVE track already put down as k seen
within AGE s, and how far from this one?  Right vs wrong holds, and new-man reports vs repeats (v100 logs)."""
import json, glob, os, collections, math
os.chdir("/root/swarm_dev")
seen = set(); rows = []
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        ledger = []
        for x in r["reads"]:
            if "why" not in x: continue
            true = x.get("true")
            if x.get("report"):
                ledger.append(true); continue
            if not (isinstance(x.get("who"), int) and x["who"] < len(ledger) and isinstance(true, int)): continue
            k = x["who"]
            kind = "right" if ledger[k] == true else ("WRONG" if true not in ledger else "other")
            best = None
            for t in x.get("trk", []):
                if t[2] == k and t[7] <= 1.0:
                    dd = math.hypot(t[1][0] - x["xy"][0], t[1][1] - x["xy"][1])
                    if best is None or dd > best[0]: best = (dd, t[7], t[8], t[3])
            rows.append((r["night"], kind, x["why"], best))
for night in (False, True):
    print("NIGHT" if night else "DAY")
    for kind in ("WRONG", "right"):
        R = [q for q in rows if q[0] == night and q[1] == kind]
        live = [q for q in R if q[3] is not None]
        print(f"   held {kind:5s}: {len(R):4d}   a live track of the same man within 1 s: {len(live):4d}   "
              + "  ".join(f">= {D} m apart: {sum(1 for q in live if q[3][0] >= D):4d}" for D in (2, 3, 4, 6, 10)))
        strong = [q for q in live if q[3][2] >= 0.5]
        print(f"        ... that track scored >= 0.5: {len(strong):4d}   " + "  ".join(f">= {D} m: {sum(1 for q in strong if q[3][0] >= D):4d}" for D in (2, 3, 4, 6, 10)))
