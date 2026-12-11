"""Missed night men by number of plain thermal frames (>= 0.85, IoU >= .5, inside), and the same for men who were got.
python plain_count.py DIRS"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); G = collections.Counter(); seeds = 0
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        seeds += 1
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        nmen = max((len(row) - 2 for row in r["timeline"]), default=0)
        for k in range(nmen):
            inside = any(len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3] for row in r["timeline"])
            if not inside: continue
            plain = [w["t"] for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                     if m[0] == k and m[3] and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5]
            n = len(plain)
            b = "0" if n == 0 else "1" if n == 1 else "2-3" if n <= 3 else "4-7" if n <= 7 else "8+"
            (G if k in got else C)[b] += 1
print("night theft seeds", seeds)
print("missed men by plain thermal frames:", dict(sorted(C.items())), "total", sum(C.values()))
print("got men by plain thermal frames:   ", dict(sorted(G.items())), "total", sum(G.values()))
