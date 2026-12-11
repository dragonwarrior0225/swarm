"""How far a man seen standing is from where he stood dt seconds earlier (truth timelines), against how far his crew
mates stand from that place: can position alone tell a man with no look on file from his mates?
  python3 drift.py [DIR]"""
import json, glob, os, sys, math, collections, random
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
random.seed(1)
DT = (10, 20, 40, 80, 160)
same = {d: [] for d in DT}; mate = {d: [] for d in DT}
samem = {d: [] for d in DT}   # the man was walking at t0 (speed > 0.8)
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    tl = {int(round(row[0])): row for row in r["timeline"]}
    nmen = r["threats"]
    def at(k, t):
        row = tl.get(t)
        if row is None or len(row) <= 2 + k or row[2 + k] is None or row[2 + k][3] != 1: return None
        return row[2 + k]
    def speed(k, t):
        a, b = at(k, t - 3), at(k, t)
        if a is None or b is None: return None
        return math.hypot(a[0] - b[0], a[1] - b[1]) / 3.0
    for k in range(nmen):
        for t0 in range(10, 380, 7):
            a0 = at(k, t0); s0 = speed(k, t0)
            if a0 is None or s0 is None: continue
            for d in DT:
                t1 = t0 + d
                a1 = at(k, t1); s1 = speed(k, t1)
                if a1 is not None and s1 is not None and s1 < 0.5:
                    (same if s0 < 0.5 else samem)[d].append(math.hypot(a0[0] - a1[0], a0[1] - a1[1]))
                if s0 < 0.5:
                    for j in range(nmen):
                        if j == k: continue
                        b1 = at(j, t1); sb = speed(j, t1)
                        if b1 is not None and sb is not None and sb < 0.5:
                            mate[d].append(math.hypot(a0[0] - b1[0], a0[1] - b1[1]))
def q(v, p): 
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else float("nan")
print("standing man at t0, standing at t0+dt: his own displacement (m)   |  a standing mate's distance from his t0 place")
for d in DT:
    s, m = same[d], mate[d]
    print(f" dt {d:4d}s  n {len(s):6d}  median {q(s,.5):5.1f}  90% {q(s,.9):5.1f}  97% {q(s,.97):5.1f}  99% {q(s,.99):5.1f} max {max(s):5.1f} |  n {len(m):6d}  3% {q(m,.03):5.1f}  10% {q(m,.1):5.1f}  25% {q(m,.25):5.1f}  median {q(m,.5):5.1f}")
print("rule 'new if farther than R0 + V*dt': share of the man himself called new (repeat risk) / share of mates called him (miss risk)")
for R0, V in ((6, 0.3), (8, 0.3), (8, 0.5), (10, 0.5), (12, 0.5), (15, 0.5), (10, 0.25), (12, 0.25), (15, 0.25), (20, 0.25), (20, 0.0), (25, 0.0), (30, 0.0), (40, 0.0)):
    line = f"  R0 {R0:2d} V {V:.2f}: "
    for d in DT:
        thr = R0 + V * d
        fs = sum(1 for x in same[d] if x > thr) / max(1, len(same[d])); fm = sum(1 for x in mate[d] if x <= thr) / max(1, len(mate[d]))
        line += f" dt{d}: {100 * fs:4.1f}% / {100 * fm:4.1f}%  "
    print(line)
print("man walking at t0 (speed > 0.5), standing at t0+dt: displacement")
for d in DT:
    s = samem[d]
    print(f" dt {d:4d}s  n {len(s):6d}  median {q(s,.5):5.1f}  90% {q(s,.9):5.1f}  99% {q(s,.99):5.1f}")
