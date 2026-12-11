"""Look-backs of v255-style flights against truth: python3 dbg/an1209d/lb_stats.py DIR [DIR...]
For each look back (entry lb=1): its result, whether the new man truly was the reported man M, who stood at M's place
(the box nearest M's look), and what became of the new man (reported valid / repeat / held / never)."""
import json, glob, os, sys, collections
c = collections.Counter(); rows = []; nf = 0; took = []
for d in [a for a in sys.argv[1:] if not a.startswith("-")]:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        reads = j.get("reads") or []
        if j.get("night") or j["threats"] < 1 or not reads:
            continue
        nf += 1
        reps = [r for r in reads if r.get("report")]
        ok = len(reps) == len(j["truth_reports"])
        men = []; k = 0
        byzi = {r.get("zi"): r for r in reads if not r.get("by")}
        for i, r in enumerate(reads):
            if r.get("by") == 2 and r.get("lb") == 1:
                main = byzi.get(r.get("main"))
                tm_new = main.get("true") if main else None
                mk = men[r["k"]] if r["k"] < len(men) else None
                same = (mk == tm_new) if isinstance(tm_new, int) and isinstance(mk, int) else None
                at_place = r.get("true")
                # what became of the new man's track afterwards
                later = [q for q in reads[i + 1:] if not q.get("by") and q.get("track") == r.get("track")]
                fate = "no later close-up"
                for q in later:
                    if q.get("report"):
                        kk = sum(1 for x in reads[:reads.index(q)] if x.get("report"))
                        fate = "reported " + (j["truth_reports"][kk]["verdict"] if ok and kk < len(j["truth_reports"]) else "?")
                        break
                    if isinstance(q.get("who"), int):
                        fate = "held as " + ("M" if q["who"] == r["k"] else "another man"); break
                    if q.get("who") == "unsure": fate = "unsure"
                    elif q.get("deferred"): fate = "put off"
                    elif q.get("partial"): fate = "half hidden"
                key = ("new man truly M" if same else "new man is NOT M" if same is False else "new man unknown",
                       r.get("res"), "at M's place: " + ("M" if isinstance(at_place, int) and at_place == mk else "nobody boxed" if r.get("box") is None else f"other ({at_place})"), fate)
                c[key] += 1; took.append(r.get("took") or 0)
                rows.append((j["seed"][:8], j["threats"], r.get("t"), key, r.get("first"), r.get("d_new"), r.get("seen")))
            if r.get("report"):
                v = j["truth_reports"][k]["verdict"] if ok and k < len(j["truth_reports"]) else "?"; k += 1
                men.append(r.get("true") if v in ("valid", "repeat") else None)
print("flights", nf, "look-backs", len(rows), "mean s", round(sum(took) / max(1, len(took)), 1))
for key, v in sorted(c.items(), key=lambda x: str(x[0])): print(f"  {v:3d} {key}")
if "-v" in sys.argv:
    for r in rows: print("   ", r)
