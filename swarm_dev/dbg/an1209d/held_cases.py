"""Missed men who had a sure close-up inside but were held / left unsure: the decisions on their close-ups.
python3 dbg/an1209d/held_cases.py DIR [DIR..] [-v]"""
import json, glob, os, sys, collections
dirs = [a for a in sys.argv[1:] if not a.startswith("-")]; verbose = "-v" in sys.argv
seen = {}
for d in dirs:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or not j.get("reads") or not any("true" in r for r in j["reads"]): continue
        seen.setdefault(str(j["seed"]), j)
C = collections.Counter(); n = 0; rowsv = []
for s, j in seen.items():
    reps = [r for r in j["reads"] if r.get("report")]
    if len(reps) != len(j["truth_reports"]): continue
    n += 1
    rep = {t["who"]["thief"] for t in j["truth_reports"] if t["verdict"] == "valid"}
    men = []; dec = collections.defaultdict(list)
    for r in j["reads"]:
        tm = r.get("true"); w = r.get("who")
        if tm is not None and r.get("p", 0) >= 0.6 and r.get("inside") and not r.get("by"):
            if isinstance(w, int) and w < len(men):
                c = next((x for x in r.get("cands") or [] if x[0] == w), None)
                kind = "right" if men[w][0] == tm else ("badbox-man" if men[w][1] != "valid" else "mate")
                dec[tm].append((r["t"], "hold", r.get("why"), kind, c[2] if c else None, c[3] if c else None, r.get("d"), r.get("p_same"), bool(r.get("gather"))))
            elif w == "unsure":
                dec[tm].append((r["t"], "unsure", r.get("why"), "", None, None, r.get("d"), r.get("p_same"), False))
            else:
                dec[tm].append((r["t"], "none", r.get("why"), "partial" if r.get("partial") else "deferred" if r.get("deferred") else "qwait" if r.get("qwait") else "", None, None, r.get("d"), r.get("p_same"), False))
        if r.get("report"):
            men.append((tm, j["truth_reports"][len(men)]["verdict"]))
    for m in range(j["threats"]):
        if m in rep or not dec[m]: continue
        ds = dec[m]
        holds = [x for x in ds if x[1] == "hold"]
        if not holds and not any(x[1] == "unsure" for x in ds): continue
        last = (holds or ds)[-1]
        if holds:
            dist = min(x[4] for x in holds if x[4] is not None) if any(x[4] is not None for x in holds) else None
            cls = "tight (< 4 m)" if dist is not None and dist < 4 else "near (4-16 m)" if dist is not None and dist < 16 else "far (>= 16 m)" if dist is not None else "?"
            k = ("held", ",".join(sorted({x[3] for x in holds})), cls, "rules: " + ",".join(sorted({str(x[2]) for x in holds})))
        else:
            k = ("unsure only", "", "", "")
        C[k] += 1
        rowsv.append((k, s[:8], j["threats"], ds))
print("flights", n, "missed men with a sure close-up, held or unsure:", sum(C.values()))
for k, v in sorted(C.items(), key=lambda kv: -kv[1]): print(f"  {v:3d} {k}")
if verbose:
    for k, s, c, ds in sorted(rowsv, key=lambda x: str(x[0])):
        print(k, s, "crew", c)
        for x in ds: print("     ", x)
