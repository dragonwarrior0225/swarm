"""False alarms on night empty seeds, paired: python3 cmp_empty.py TAG  (f5e_v100 vs f5e_TAGn, f6e_v100 vs f6e_TAG)"""
import json, glob, os, sys
os.chdir("/root/swarm_dev")
tag = sys.argv[1]
ta = tb = n = 0
for a, b in (("f5e_v100", f"f5e_{tag}n"), ("f6e_v100", f"f6e_{tag}")):
    na = nb = k = 0
    for f in glob.glob(f"c40/{b}/*.json"):
        fa = f"c40/{a}/{os.path.basename(f)}"
        if not os.path.exists(fa): continue
        rb, ra = json.load(open(f)), json.load(open(fa))
        if not rb["night"] or rb["threats"] != 0: continue
        k += 1; na += sum(v != "valid" for v in ra["verdicts"]); nb += sum(v != "valid" for v in rb["verdicts"])
    print(f"{b:12s} night empties {k:4d}  FA v100 {na:3d}  {tag} {nb:3d}")
    ta += na; tb += nb; n += k
print(f"ALL night empties {n}  FA v100 {ta}  {tag} {tb}  diff {tb - ta:+d}")
