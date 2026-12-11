"""Day regression: is a candidate's day behaviour the same as v100's on the same seeds?  python day_regress.py DIRS"""
import json, glob, os, sys
os.chdir("/root/swarm_dev")
base = {}
for b in "a100,f5_v100,f5e_v100,f6e_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f), f)
same = diff = 0; dm = 0; cm = 0; bm = 0; errs = 0; nl = 0; cov = 0.0
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        a = json.load(open(f)); b = json.load(open(base[s]))
        errs += bool(a.get("errors")); nl += not a.get("landed"); cov += a["coverage"] - b["coverage"]
        cm += a["missed"] + a["fa"]; bm += b["missed"] + b["fa"]
        if a["verdicts"] == b["verdicts"] and a["missed"] == b["missed"] and abs(a["score"] - b["score"]) < 1e-6: same += 1
        else:
            diff += 1
            print("differs", s[:8], "night" if a["night"] else "day", "threats", a["threats"], "| v100", b["verdicts"], "missed", b["missed"], f"score {b['score']:.4f}", "| cand", a["verdicts"], "missed", a["missed"], f"score {a['score']:.4f}",
                  "| report times", [q["t"] for q in b["truth_reports"]], [q["t"] for q in a["truth_reports"]])
print(f"identical {same}  different {diff}  | mistakes v100 {bm} cand {cm} | agent errors {errs} not landed {nl} coverage diff {cov / max(1, same + diff):+.5f}")
