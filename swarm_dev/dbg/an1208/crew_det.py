"""Why crew men are not detected / scored low: per frame a man is in the thermal picture (after he came in, before his
report), his box height, how much another thief's box covers him, the best detection on him (IoU) and its score.
Split: missed men vs reported men (until report), crews >= 2, on the fresh v223 flights.   python3 dbg/an1208/crew_det.py"""
import json, os, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm223.json"))


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def cover(a, b):
    """share of box a covered by box b"""
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return w * h / max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))


rows = []
for s in plan["stage1_theft"] + plan["stage2_theft"]:
    r = json.load(open(f"c40/k223_t/{s}.json"))
    n = int(r["threats"])
    if n < 2:
        continue
    valid = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    dets = {round(fr["t"], 2): fr["dets"] for fr in r["nframes"]}
    for fr in r["tframes"]:
        t = fr["t"]
        D = dets.get(round(t, 2))
        if D is None:
            continue
        thieves = [l for l in fr["labs"] if l[0] == "thief"]
        for l in thieves:
            if not l[6]:
                continue
            k = int(l[1])
            if k in valid and t > valid[k]:
                continue
            box = l[2:6]
            h = box[3] - box[1]
            cov = max((cover(box, q[2:6]) for q in thieves if q is not l), default=0.0)
            best = max(D, key=lambda q: iou(q[2:6], box), default=None)
            bi = iou(best[2:6], box) if best is not None else 0.0
            # is that detection closer to another thief?
            stolen = False
            if best is not None and bi >= 0.3:
                stolen = any(q is not l and iou(best[2:6], q[2:6]) > bi for q in thieves)
            man_s = best[1] if (best is not None and bi >= 0.5 and best[0] == 0) else 0.0
            rows.append(dict(missed=k not in valid, n=n, h=h, cov=cov, bi=bi, s=man_s, stolen=stolen,
                             prone=(box[2] - box[0]) > 1.2 * h))
for miss in (True, False):
    sel = [o for o in rows if o["missed"] == miss]
    print(f"\n{'MISSED' if miss else 'REPORTED (until report)'} men: frames in picture {len(sel)}")
    for lo, hi in ((0, 10), (10, 14), (14, 20), (20, 30), (30, 999)):
        ss = [o for o in sel if lo <= o["h"] < hi]
        if not ss:
            continue
        print(f"   h {lo:3d}-{hi:3d} px: {len(ss):5d} frames | detected (IoU>=.5 man) {np.mean([o['s'] > 0 for o in ss]):.2f}"
              f" | score>=.8 {np.mean([o['s'] >= 0.8 for o in ss]):.2f} | covered >30% by another thief {np.mean([o['cov'] > 0.3 for o in ss]):.2f}"
              f" | det closer to another thief {np.mean([o['stolen'] for o in ss]):.2f} | wider than tall {np.mean([o['prone'] for o in ss]):.2f}")
    cov = [o for o in sel if o["cov"] > 0.3]
    free = [o for o in sel if o["cov"] <= 0.3 and o["h"] >= 14]
    print(f"   covered >30%: {len(cov)} frames, detected {np.mean([o['s'] > 0 for o in cov]) if cov else 0:.2f}, score>=.8 {np.mean([o['s'] >= 0.8 for o in cov]) if cov else 0:.2f}")
    print(f"   free and >= 14 px: {len(free)} frames, detected {np.mean([o['s'] > 0 for o in free]) if free else 0:.2f}, score>=.8 {np.mean([o['s'] >= 0.8 for o in free]) if free else 0:.2f}")
