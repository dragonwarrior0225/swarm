"""What reports straight from thermal frames could do, from funnel logs (thieves only):
  per missed man, thermal frames with a person detection >= T on him (IoU as the judge reads it);
  over all men, how such detections split into valid / bad box / outside.
  python3 trep_potential.py DIR [T] [NEED]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1]; T = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85; NEED = int(sys.argv[3]) if len(sys.argv) > 3 else 2
C = collections.Counter(); rescued = 0; missed = 0; ex = []
byh = collections.Counter()
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    if not r["night"]: continue
    got = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    per = collections.defaultdict(list)
    for w in r["wide"]:
        if w["net"] != "thermal": continue
        for m in w["men"]:
            if len(m) > 6 and m[5] == 0 and m[6] >= T:
                ok_h = 12 <= w["hag"] <= 21.5
                v = "valid" if (m[7] >= 0.5 and m[3] == 1) else "outside (IoU ok)" if m[7] >= 0.5 else "bad box inside" if m[3] == 1 else "bad box outside"
                if not ok_h: v = "wrong height: " + v
                C[v] += 1
                hb = "<14" if m[2] < 14 else "14-20" if m[2] < 20 else "20-30" if m[2] < 30 else "30-50" if m[2] < 50 else "50+"
                byh[(v, hb)] += 1
                per[m[0]].append((w["t"], v, m[6], m[2]))
    for k in range(r["threats"]):
        if k in got: 
            # earlier than the real report?
            e = [x for x in per.get(k, []) if x[1] == "valid"]
            if len(e) >= NEED and e[NEED - 1][0] < got[k] - 1.0: C["reported men: thermal would have been earlier"] += 1
            C["reported men"] += 1
            continue
        missed += 1
        e = [x for x in per.get(k, []) if x[1] == "valid"]
        if len(e) >= NEED:
            rescued += 1; ex.append((str(r["seed"])[:8], k, len(e), e[0][0]))
print(D, "night; threshold", T, "frames needed", NEED)
print("  thermal person detections on thieves:", dict(C))
print("  by box height:", dict(sorted(byh.items())))
print(f"  missed men {missed}; with >= {NEED} valid thermal frames: {rescued}")
print("  ", ex[:20])
