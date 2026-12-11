"""Repeat reports by day: what the same-man rules saw when the second report of a man went out.
python3 dbg/an1209d/repeat_cases.py DIR [DIR..]"""
import json, glob, os, sys, collections
C = collections.Counter(); n = 0
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*.json")):
        j = json.load(open(f))
        if j.get("night") or not j.get("reads") or not any("true" in r for r in j["reads"]): continue
        reps = [r for r in j["reads"] if r.get("report")]
        if len(reps) != len(j["truth_reports"]): continue
        n += 1; men = []
        for r in j["reads"]:
            if not r.get("report"): continue
            v = j["truth_reports"][len(men)]; tm = r.get("true")
            if v["verdict"] == "repeat":
                w = [i for i, m in enumerate(men) if m[0] == tm and m[1] == "valid"]
                c = next((x for x in r.get("cands") or [] if w and x[0] == w[0]), None)
                vs = (r.get("vs") or {}).get(str(w[0])) if w else None
                key = ("by" if r.get("by") else "main", r.get("why"), vs[0] if vs else None)
                C[key] += 1
                print(os.path.basename(f)[:8], "crew", j["threats"], "t", r["t"], "by" if r.get("by") else "", "why", r.get("why"), "p", r.get("p"), "p_same", r.get("p_same"),
                      "| first report at", men[w[0]][2] if w else None, "| cand(d, dist, dt)", [round(float(x), 2) for x in c[1:4]] if c else None, "| vs", vs, "| ntr", r.get("ntr"), "runner" if r.get("runner") else "")
            men.append((tm, v["verdict"], r["t"]))
print("flights", n, dict(C))
