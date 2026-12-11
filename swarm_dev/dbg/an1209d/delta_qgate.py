"""Seeds of a v250 dev dir where v251's box-confidence gate would fire (a report with p < QG_P and refiner q < QG_Q, not a
runner): python3 dbg/an1209d/delta_qgate.py CAND_DIR OUT_JOBS AGENT OUT_DIR  -> jobs file lines 'AGENT OUT_DIR SEED'.
Flights without a close-up log (`reads`) are listed too (unknown)."""
import json, glob, sys, os
d, out, agent, odir = sys.argv[1:5]
fire, unknown, n = [], [], 0
for f in sorted(glob.glob(os.path.join(d, "*.json"))):
    j = json.load(open(f)); n += 1
    r = j.get("reads")
    if r is None:
        (unknown if j["threats"] else []).append(j["seed"]); continue
    if any(x.get("report") and not x.get("runner") and x.get("ref") and (x.get("p") or 0) < 0.8 and x["ref"][1] < 0.82 for x in r):
        fire.append(j["seed"])
open(out, "w").write("".join(f"{agent} {odir} {s}\n" for s in fire + unknown))
print("flights", n, "gate fires in", len(fire), "unknown (no reads)", len(unknown))
