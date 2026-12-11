"""The close-up net on the agent's own close-ups (funnel logs): share of well-aimed close-ups of a man (his truth box's
centre within 60 px of the image centre, longer side >= 50 px) scored person >= 0.6, by what he was doing, day / night.
  python zoom_by_stage.py DIR[,DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
T = collections.defaultdict(lambda: [0, 0, 0, 0])
R = collections.defaultdict(lambda: [0, 0])
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["threats"]: continue
        for x in r["reads"]:
            if x.get("gather"): pass
            for lab in x.get("labs", []):
                if lab[0] != "thief": continue
                k = lab[1]
                cx, cy = (lab[2] + lab[4]) / 2, (lab[3] + lab[5]) / 2
                if math.hypot(cx - 320, cy - 240) > 60: continue
                w, h = lab[4] - lab[2], lab[5] - lab[3]
                if max(w, h) < 50: continue
                tl = next((row for row in r["timeline"] if abs(row[0] - x["t"]) < 0.6 and len(row) > 2 + k and row[2 + k]), None)
                if tl is None: continue
                m = tl[2 + k]
                stage = m[5] or m[2]
                stage = stage.replace("reaction: ", "")
                p = x.get("p") or 0.0
                e = T[(r["night"], stage)]
                e[0] += 1; e[1] += p >= 0.6; e[2] += p >= 0.45; e[3] += (x.get("cls") == 1 and (x.get("dog") or 0) >= 0.5)
                rng = math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1]) if x.get("xy") else 0
                rb = "0-25" if rng < 25 else "25-40" if rng < 40 else "40-60" if rng < 60 else "60+"
                e2 = R[(r["night"], rb, "upright" if h / max(1.0, w) >= 1.6 else "low")]
                e2[0] += 1; e2[1] += p >= 0.6
for night in (False, True):
    print("NIGHT" if night else "DAY")
    for key in sorted(T, key=lambda z: -T[z][0]):
        if key[0] != night or T[key][0] < 15: continue
        e = T[key]
        print(f"   {key[1]:22s} close-ups {e[0]:5d}  person>=0.6 {100.0 * e[1] / e[0]:5.1f}%  >=0.45 {100.0 * e[2] / e[0]:5.1f}%  read as animal>=0.5 {100.0 * e[3] / e[0]:5.1f}%")
    for rb in ("0-25", "25-40", "40-60", "60+"):
        print("     range", rb, "m:", "  ".join(f"{pose} {100.0 * R[(night, rb, pose)][1] / max(1, R[(night, rb, pose)][0]):.0f}% of {R[(night, rb, pose)][0]}" for pose in ("upright", "low")))
