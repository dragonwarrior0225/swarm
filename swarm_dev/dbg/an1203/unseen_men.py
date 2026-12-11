"""Missed night men never in a thermal frame while inside (>= 20 s inside): when they stepped in, how near the drone
came to their place before and after that.  python unseen_men.py DIRS"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); rows = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        tl = r["timeline"]
        nmen = max((len(row) - 2 for row in tl), default=0)
        for k in range(nmen):
            if k in got: continue
            ins = [(row[0], row[2 + k], row[1]) for row in tl if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if len(ins) < 20: continue
            th = [m for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3]]
            if th: continue
            t0, t1 = ins[0][0], ins[-1][0]
            # his mean place while inside; the drone's nearest pass before he stepped in, and while he was inside
            px = sum(m[0] for _t, m, _d in ins) / len(ins); py = sum(m[1] for _t, m, _d in ins) / len(ins)
            before = min((math.hypot(row[1][0] - px, row[1][1] - py) for row in tl if row[0] < t0 and row[1][2] > 5), default=None)
            during = min((math.hypot(d[0] - m[0], d[1] - m[1]) for _t, m, d in ins), default=None)
            stages = collections.Counter(m[2] for _t, m, _d in ins)
            react = collections.Counter(m[5] for _t, m, _d in ins if m[5])
            heard_t = next((t for t, m, _d in ins if m[4]), None)
            kind = ("drone had passed within 30 m before he stepped in, never came within 40 m after" if before is not None and before < 30 and during > 40 else
                    "drone came within 25 m while he was inside" if during < 25 else "drone came within 25-40 m while inside" if during < 40 else "other")
            C[kind] += 1
            rows.append((kind, str(r["seed"])[:8], k, round(t0), round(t1), None if before is None else round(before), round(during), dict(stages.most_common(3)), dict(react), heard_t))
print(dict(C))
for q in sorted(rows, key=str): print("  ", q)
