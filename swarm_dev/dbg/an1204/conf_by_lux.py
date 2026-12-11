"""Night men whose 7x close-ups show them near the centre: how often does the close-up net ever read them as a person,
by moon light?  Per man: best person score over his centred close-ups; and per close-up read rate by size.
  python conf_by_lux.py [DIRS]"""
import json, glob, os, sys, collections, math
import numpy as np
os.chdir("/root/swarm_dev")
DIRS = sys.argv[1] if len(sys.argv) > 1 else "a100,f5_v100,f6_v100"
lux = json.load(open("c40/moon_lux.json"))
def lc(s):
    v = lux[s][0]
    return "dark" if v < 0.0111 else "dim" if v < 0.0226 else "moonlit"
men = collections.defaultdict(lambda: collections.defaultdict(list)); rep = collections.defaultdict(set); nmen = collections.Counter()
per = collections.defaultdict(list)
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        s = os.path.basename(f)[:-5]
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("night") or not r.get("threats") or "reads" not in r or s not in lux:
            continue
        c = lc(s); nmen[c] += int(r["threats"])
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q.get("who"):
                rep[c].add((s, q["who"]["thief"]))
        for x in r["reads"]:
            if "labs" not in x:
                continue
            th = [l for l in x["labs"] if l[0] == "thief"]
            if not th:
                continue
            best = min(th, key=lambda l: math.hypot((l[2] + l[4]) / 2 - 320, (l[3] + l[5]) / 2 - 240))
            off = math.hypot((best[2] + best[4]) / 2 - 320, (best[3] + best[5]) / 2 - 240)
            if off > 100:
                continue
            h, w = best[5] - best[3], best[4] - best[2]
            p = float(x.get("p") or 0.0)
            men[c][(s, best[1])].append((p, max(h, w), h / max(1.0, w), float(x.get("dog") or 0), x.get("dep"), bool(best[6])))
            per[c].append((p, max(h, w), h / max(1.0, w), bool(best[6])))
for c in ("dark", "dim", "moonlit"):
    M = men[c]
    best = {k: max(v)[0] for k, v in M.items()}
    never = [k for k, b in best.items() if b < 0.6]
    print(f"\n{c}: men {nmen[c]}, reported {len(rep[c])} ({len(rep[c]) / nmen[c]:.3f}); men with a centred close-up {len(M)} ({len(M) / nmen[c]:.3f});"
          f" of those never read >= 0.6: {len(never)} ({len(never) / max(1, len(M)):.3f}), never >= 0.45: {sum(b < 0.45 for b in best.values())}")
    print(f"   never-read men: reported anyway {sum(k in rep[c] for k in never)}; close-ups each 1: {sum(len(M[k]) == 1 for k in never)}  2-3: {sum(2 <= len(M[k]) <= 3 for k in never)}  4+: {sum(len(M[k]) >= 4 for k in never)}")
    print(f"   men read >= 0.6 at least once but not reported: {sum(1 for k, b in best.items() if b >= 0.6 and k not in rep[c])}")
    P = np.array([(a[0], a[1], a[2], a[3]) for a in per[c]])
    for lo, hi in ((0, 60), (60, 100), (100, 150), (150, 220), (220, 999)):
        m = (P[:, 1] >= lo) & (P[:, 1] < hi)
        if m.sum():
            ins = m & (P[:, 3] > 0)
            print(f"   box {lo:3d}-{hi:3d} px: n {m.sum():5d}  read >= 0.6: {np.mean(P[m, 0] >= 0.6):.2f}   (inside the fence only: n {ins.sum()} {np.mean(P[ins, 0] >= 0.6) if ins.sum() else float('nan'):.2f})")
    up = P[:, 2] >= 1.3
    print(f"   upright boxes (h/w >= 1.3): n {up.sum()} read {np.mean(P[up, 0] >= 0.6):.2f} | low boxes: n {(~up).sum()} read {np.mean(P[~up, 0] >= 0.6):.2f}")
