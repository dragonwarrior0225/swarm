"""Bystander decisions of v253-style flights against truth: python3 dbg/an1209d/by_stats.py DIR [DIR...]
Ledger man k = the k-th entry with report (main or bystander) in the close-up log; his truth = that entry's truth."""
import json, glob, os, sys, collections
c = collections.Counter(); rep = collections.Counter(); ex = []; nf = 0
gate = []
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        reads = j.get("reads") or []
        if j.get("night") or j["threats"] < 1 or not reads: continue
        reps = [r for r in reads if r.get("report")]
        if len(reps) != len(j["truth_reports"]): c["(log mismatch flights)"] += 1; continue
        nf += 1
        men = []; k = 0
        for r in reads:
            if r.get("by") == 1:
                tm = r.get("true")
                reported_before = tm in [m for m in men if isinstance(m, int)]
                kind = "thief already reported" if reported_before else ("thief NOT yet reported" if isinstance(tm, int) else f"not a thief ({tm})")
                who = r.get("who")
                if isinstance(who, int):
                    dec = "held right" if (who < len(men) and men[who] == tm) else "held WRONG"
                else:
                    dec = "new, reported" if r.get("report") else "new, not reported"
                c[(kind, dec)] += 1
                if kind == "thief NOT yet reported" and dec == "new, not reported":
                    why = ("outside/at fence" if (r.get("inside_by") or 0) < 1.0 else "not whole" if not r.get("whole") else "score < 0.85" if r.get("p", 0) < 0.85
                           else "p_same not low" if (r.get("why") == "look") else "other")
                    c[("   why not reported:", why)] += 1
                    if why == "score < 0.85": gate.append((r.get("p"), (r.get("ref") or [None, None])[1], r.get("iou"), r.get("iou_ref")))
                if kind == "thief already reported" and dec.startswith("new"):
                    ex.append((j["seed"][:8], r.get("t"), r.get("p"), r.get("why"), r.get("p_same"), r.get("looks"), r.get("skip"), bool(r.get("report"))))
            if r.get("report"):
                v = j["truth_reports"][k]["verdict"]; k += 1
                men.append(r.get("true") if v in ("valid", "repeat") else None)
                rep[("bystander report" if r.get("by") else "main report", v)] += 1
print("flights", nf)
for key, v in sorted(c.items(), key=lambda x: str(x[0])): print(f"  {v:4d} {key}")
print("reports:", dict(sorted(rep.items())))
print("reported men taken for new as bystanders:"); [print("   ", e) for e in ex[:20]]
if gate:
    print("unreported whole inside bystanders scored < 0.85: (p, refiner q, raw IoU, refined IoU)")
    for g in sorted(gate, key=lambda g: -(g[1] or 0))[:40]: print("   ", g)
