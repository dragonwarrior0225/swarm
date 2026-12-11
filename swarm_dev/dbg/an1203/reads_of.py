"""Full close-up records of one man.  python reads_of.py DIRS SEEDPREFIX MAN"""
import json, glob, os, sys
os.chdir("/root/swarm_dev")
pref, k = sys.argv[2], int(sys.argv[3])
for d in sys.argv[1].split(","):
    for f in glob.glob(f"c40/{d}/{pref}*.json"):
        r = json.load(open(f))
        print(os.path.basename(f), "night", r["night"], "crew", r["threats"], "missed", r["missed"], "fa", r["fa"])
        for x in r["reads"]:
            if x.get("true") == k or (len(sys.argv) > 4):
                y = {a: (round(b, 2) if isinstance(b, float) else b) for a, b in x.items() if a not in ("labs", "cands", "ref", "emb")}
                print("   ", y)
                if x.get("cands"): print("        cands", [[round(v, 2) if isinstance(v, float) else v for v in c] for c in x["cands"]][:4])
        print("   reports", [(q["t"], q["verdict"], (q.get("who") or {}).get("thief")) for q in r["truth_reports"]], "paths", r.get("rep_paths"))
