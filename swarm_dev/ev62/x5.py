"""Runs on the A/B seeds scored as the leaderboard scores them: the cross-seed x5 rule (every missed man and every false
alarm sets 5 of the best seeds to 0), on the natural mix of the 340 checked seeds (135 theft + 205 empty; the A/B set
holds all 135 theft seeds and 60 of the empty ones, whose false alarms are scaled to 205).

  python x5.py v19 v20G v21 ...      (seeds every named run has finished)
"""
import json
import statistics as st
import sys

E = "/root/swarm_dev/ev62"
th_all = [int(x) for x in open(f"{E}/ab_theft.txt").read().split()]
em_all = [int(x) for x in open(f"{E}/ab_empty60.txt").read().split()]
runs = {}
for n in sys.argv[1:]:
    runs[n] = {json.loads(l)["seed"]: json.loads(l) for l in open(f"{E}/{n}.jsonl") if l.strip()}
common = set.intersection(*(set(v) for v in runs.values()))
th = [s for s in th_all if s in common]
em = [s for s in em_all if s in common]
print(f"{len(th)} theft seeds, {len(em)} empty seeds in common")
print(f"{'run':8} {'misses':>7} {'FA':>4} {'FA empty':>8} {'mistakes/seed':>14} {'plain mean':>10} {'x5 score':>9}")
base = None
for n, R in runs.items():
    m = sum(R[s]["missed"] for s in th)
    fa = sum(R[s]["false_alarms"] for s in th)
    fe = sum(R[s]["false_alarms"] for s in em)
    mist = (m + fa) * 135 / max(1, len(th)) + fe * 205 / max(1, len(em))
    mean = (135 * st.mean(R[s]["score"] for s in th) + 205 * (st.mean(R[s]["score"] for s in em) if em else 1.0)) / 340
    per = mist / 340
    print(f"{n:8} {m:7d} {fa:4d} {fe:8d} {per:14.3f} {mean:10.4f} {max(0.0, mean - 5 * per):9.3f}")
    if base is None:
        base = (n, R)
    else:
        bn, B = base
        d = [(R[s]["missed"] + R[s]["false_alarms"]) - (B[s]["missed"] + B[s]["false_alarms"]) for s in th + em]
        se = st.pstdev(d) * len(d) ** 0.5
        print(f"         mistakes vs {bn}: {sum(d):+d} (se {se:.1f}); seeds fewer {sum(x < 0 for x in d)}, more {sum(x > 0 for x in d)}")
