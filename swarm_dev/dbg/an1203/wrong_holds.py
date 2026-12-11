"""Wrong holds: close-ups of a never-reported man that the identity rule took for a reported man.  Lists the hold's
time and rule, the look distance, and the times of the held man's own report / looks (for picture dumps).
  python wrong_holds.py DIRS [day|night]"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
when = sys.argv[2] if len(sys.argv) > 2 else "day"
C = collections.Counter(); out = []
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["threats"] or r["night"] != (when == "night"): continue
        reps = r["truth_reports"]
        ledger = [(q.get("who") or {}).get("thief") if q["verdict"] in ("valid", "repeat", "not_threat") else None for q in reps]
        rep_time = [q["t"] for q in reps]
        got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q["who"]}
        for x in r["reads"]:
            k = x.get("true"); w = x.get("who")
            if not isinstance(k, int) or not isinstance(w, int) or not x.get("inside"): continue
            held_as = ledger[w] if w < len(ledger) else None
            if held_as == k:
                C["right holds"] += 1; continue
            if k in got and min(q["t"] for q in reps if q["verdict"] == "valid" and q["who"] and q["who"]["thief"] == k) < x["t"]:
                C["hold on a reported man, wrong ledger entry (harmless)"] += 1; continue
            C["WRONG holds (man not yet reported)"] += 1
            C[("wrong hold by rule", x.get("why"))] += 1
            if k not in got: C["wrong holds of men never reported"] += 1
            cand = next((c for c in (x.get("cands") or []) if c[0] == w), None)
            out.append((str(r["seed"]), k, x["t"], x.get("why"), w, held_as, None if w >= len(rep_time) else rep_time[w], round(x.get("p", 0), 2),
                        None if cand is None else [round(v, 2) if isinstance(v, float) else v for v in cand[:6]], k in got, r["threats"]))
for k, v in sorted(C.items(), key=lambda z: str(z)): print(f"   {str(k):70s} {v}")
for o in out: print(o)
