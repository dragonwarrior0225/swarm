"""Seeds (funnel logs) where a report close-up also showed another inside thief >= 40 px who was finally missed."""
import json, glob, os, sys
os.chdir("/root/swarm_dev")
d = sys.argv[1] if len(sys.argv) > 1 else "c40/fn_v100"
rows = []
for f in sorted(glob.glob(d + "/*.json")):
    r = json.load(open(f))
    if r["threats"] < 2: continue
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    n = 0
    for x in r["reads"]:
        if not x.get("report"): continue
        for l in x.get("labs", []):
            if l[0] == "thief" and l[6] and l[1] not in got and max(l[4] - l[2], l[5] - l[3]) >= 40:
                n += 1
    if n: rows.append((r["night"], n, r["seed"], r["threats"], r["valid"], r["fa"], r["missed"]))
for row in sorted(rows, key=lambda z: (z[0], -z[1])): print(row)
