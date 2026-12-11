"""Missed night men who were plain in thermal frames: at those frames, how far (place, time) the nearest man reported
before stood - is a thermal-frame report blocked by the reach gate (2 m/s x dt + 10 m), and would the place rule
min(5 + 1.2 dt, 35 m) allow it?   python trep_block.py DIRS"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); ex = []
def pos(tl, t, k):
    row = min(tl, key=lambda z: abs(z[0] - t))
    return row[2 + k] if 2 + k < len(row) else None
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        reps = [q for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")]
        got = {q["who"]["thief"] for q in reps}
        nmen = max((len(row) - 2 for row in r["timeline"]), default=0)
        for k in range(nmen):
            if k in got: continue
            plain = [(w["t"], m, w) for w in r["wide"] if w["net"] == "thermal" for m in w["men"]
                     if m[0] == k and m[3] and m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5]
            if len(plain) < 2: continue
            best = None     # the frame at which he is least blocked
            for t, m, w in plain:
                me = pos(r["timeline"], t, k)
                if me is None: continue
                gate_block = rule_block = False; near = None
                for q in reps:
                    if q["t"] >= t: continue
                    j = q["who"]["thief"]
                    dt = t - q["t"]
                    # the agent's last sight of him: unknown; take his place at the report and his place now, the nearer
                    cand = [q["who"]["xy"]]
                    pj = pos(r["timeline"], t, j)
                    if pj is not None: cand.append(pj[:2])
                    dist = min(math.hypot(me[0] - c[0], me[1] - c[1]) for c in cand)
                    if dist - (2.0 * dt + 4.0) <= 6.0: gate_block = True
                    if dist <= min(5.0 + 1.2 * dt, 35.0): rule_block = True
                    if near is None or dist < near[0]: near = (round(dist, 1), round(dt, 1))
                state = "nobody reported yet" if near is None else ("blocked by both" if rule_block else "gate blocks, place rule allows" if gate_block else "free")
                rank = {"nobody reported yet": 0, "free": 1, "gate blocks, place rule allows": 2, "blocked by both": 3}[state]
                if best is None or rank < best[0]: best = (rank, state, near, t, m[6], round(max(m[1], m[2])))
            if best is None: continue
            C[best[1]] += 1
            ex.append((best[1], str(r["seed"])[:8], k, len(plain), best[2], best[3]))
print(dict(C))
for q in sorted(ex): print("   ", q)
