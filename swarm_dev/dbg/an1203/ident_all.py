"""Every identity decision of v100 on the natural-mix logs (a100, f5_v100, f6_v100), with the truth:
  - hold (who = ledger man k): right if k's report was of the same thief (or k's report hit nothing and this is the man
    that report was aimed at: unknown -> 'phantom');
  - new (report): right if the thief was not validly reported before, else a repeat.
Writes rows to ident_rows.json for counterfactual rule tests.  python ident_all.py"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
rows = []; seen = set()
for D in ("a100", "f5_v100", "f6_v100"):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if not r["threats"]: continue
        reps = r["truth_reports"]
        valid_first = {}
        for i, q in enumerate(reps):
            if q["verdict"] == "valid" and q["who"]: valid_first.setdefault(q["who"]["thief"], (i, q["t"]))
        finally_got = set(valid_first)
        nrep = 0
        for x in r["reads"]:
            if x.get("report"): nrep += 1
            k = x.get("true")
            who = x.get("who"); why = x.get("why")
            if why is None or x.get("gather"): continue
            led = []   # truth of each ledger entry at this time: thief id or None
            n_made = nrep - (1 if x.get("report") else 0)
            for q in reps[:n_made]:
                led.append(q["who"]["thief"] if q.get("who") else None)
            row = dict(seed=s[:-5], night=r["night"], crew=r["threats"], t=x["t"], true=k if isinstance(k, int) else str(k), inside=x.get("inside"),
                       who=who, why=why, p=x.get("p"), p_same=x.get("p_same"), cands=x.get("cands"), led=led, report=bool(x.get("report")),
                       unsure=bool(x.get("unsure")), deferred=bool(x.get("deferred")), partial=bool(x.get("partial")), far_defer=bool(x.get("far_defer")),
                       got=(k in finally_got) if isinstance(k, int) else None, xy=x.get("xy"), drone=x.get("drone"), track=x.get("track"),
                       nlab=len([l for l in x.get("labs", []) if l[0] == "thief"]))
            rows.append(row)
json.dump(rows, open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/ident_rows.json", "w"))
print("seeds", len(seen), "decision rows", len(rows))
C = {True: collections.Counter(), False: collections.Counter()}
for x in rows:
    c = C[x["night"]]
    k = x["true"]
    if not isinstance(k, int): 
        c[("box not on a thief", x["why"], "report" if x["report"] else "hold" if isinstance(x["who"], int) else "other")] += 1; continue
    in_led = k in x["led"]
    if isinstance(x["who"], int):
        j = x["led"][x["who"]] if x["who"] < len(x["led"]) else "?"
        res = "right" if j == k else ("phantom" if j is None else "WRONG")
        c[("hold", x["why"], res + ("" if res != "WRONG" else (" (man got later)" if x["got"] else " (man MISSED)")))] += 1
    elif x["report"]:
        c[("new", x["why"], "right" if not in_led else "REPEAT")] += 1
    else:
        kind = "unsure" if x["unsure"] else "deferred" if x["deferred"] else "partial" if x["partial"] else "far_defer" if x["far_defer"] else "other"
        c[(kind, x["why"], "man in ledger" if in_led else "man new")] += 1
for n in (False, True):
    print("==== NIGHT" if n else "==== DAY")
    for key in sorted(C[n], key=lambda z: (z[0], z[1], z[2])): print("   ", key, C[n][key])
