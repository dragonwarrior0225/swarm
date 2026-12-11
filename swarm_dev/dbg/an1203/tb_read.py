"""Blockers of thermal-frame reports for missed men (collect133 logs): per missed man, for each thermal frame where a
track at or over 0.80 sat on him while he was inside, the logged reason; summary of the LEAST blocked frame per man.
Also checks the rerun equals the arm A log.   python tb_read.py DIR [show]"""
import json, glob, os, sys, collections, re
os.chdir("/root/swarm_dev")
D = sys.argv[1]; show = len(sys.argv) > 2
base = {}
for b in "a140n,f5_v140n,f6_v140n".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base[os.path.basename(f)] = f
C = collections.Counter(); same = diff = 0
def norm(why):
    out = []
    for w in why.split("; "):
        w = re.sub(r"man \d+ could be here", "reach gate (a reported man could be here)", w)
        w = re.sub(r"^man \d+$", "track held as a reported man", w)
        w = re.sub(r"inside by .*", "inside margin", w)
        w = re.sub(r"dead/dogged.*", "dead/dogged", w)
        w = re.sub(r"th_hits \d+", "fewer than 2 hits", w)
        w = re.sub(r"height .*", "height", w)
        out.append(w)
    return sorted(set(out))
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); s = os.path.basename(f)
    if s in base:
        r0 = json.load(open(base[s]))
        if r0["verdicts"] == r["verdicts"] and r0["missed"] == r["missed"]: same += 1
        else: diff += 1
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    for k in r["stages"]:
        k = int(k)
        if k in got: continue
        rows = [x for x in r["tblock"] if len(x) > 13 and x[10] == "thief" and x[11] == k and x[13] == 1 and x[12] >= 0.5]
        if not rows: continue
        C["missed men with a thermal track >= 0.80 on them inside"] += 1
        best = min(rows, key=lambda x: len(norm(x[5])))
        nb = norm(best[5])
        C[("least blocked frame: " + " + ".join(nb))] += 1
        allr = collections.Counter(w for x in rows for w in norm(x[5]))
        if show: print(s[:8], "man", k, "frames", len(rows), "least blocked:", best[0], best[5], "| all:", dict(allr))
print("rerun equals arm A log:", same, "differs:", diff)
for k, v in sorted(C.items(), key=lambda z: -z[1]): print(f"   {v:3d}  {k}")
