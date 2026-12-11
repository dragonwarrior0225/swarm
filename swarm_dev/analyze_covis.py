"""How much "seen at the same time" evidence could fix the agent's identity decisions (frames63.py logs).

  python analyze_covis.py DIR [min_score min_dist_m min_gap_px]

A pair of person detections in one frame counts as two men when both score >= min_score, they are placed at least
min_dist_m apart and their boxes are at least min_gap_px apart in the image. Reports: how often such pairs really are
two different thieves; the crew estimate k (the most men seen at once so far) against the true crew; and, for each
close-up decision the agent made (hold as the same man, or report as new), whether "k > men reported" or "k <= men
reported" would have pointed the other way, and whether that would have been right.
"""
import glob
import itertools
import json
import math
import sys

DIR = sys.argv[1]
S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
D = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
GAP = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0


def gap(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def distinct_count(dets):
    """The largest set of detections that are pairwise two men (greedy, by score)."""
    ds = sorted([d for d in dets if d[0] >= S], key=lambda d: -d[0])
    chosen = []
    for d in ds:
        if all(math.hypot(d[1] - c[1], d[2] - c[2]) >= D and gap(d[3], c[3]) >= GAP for c in chosen):
            chosen.append(d)
    return chosen


rows = []
for f in sorted(glob.glob(f"{DIR}/*.json")):
    try:
        rows.append(json.load(open(f)))
    except Exception:
        pass
pair_kinds = {"two thieves": 0, "one thief twice": 0, "with a non-thief": 0}
k_vs = {}
fix = dict(held_new_would_report=0, held_same_would_report=0, rep_same_would_hold=0, rep_new_would_hold=0)
for r in rows:
    frames = sorted(r["frames"], key=lambda f: f["n"])
    kmax_at = []
    kmax = 0
    for f in frames:
        ch = distinct_count(f["dets"])
        for a, b in itertools.combinations(ch, 2):
            if isinstance(a[4], int) and isinstance(b[4], int):
                pair_kinds["two thieves" if a[4] != b[4] else "one thief twice"] += 1
            else:
                pair_kinds["with a non-thief"] += 1
        kmax = max(kmax, len(ch))
        kmax_at.append((f["n"], kmax))
    k_vs[(r["threats"], min(kmax, 4))] = k_vs.get((r["threats"], min(kmax, 4)), 0) + 1

    def k_at(n):
        k = 0
        for fn, kk in kmax_at:
            if fn <= n:
                k = kk
        return k

    for a in r["reads"]:
        if not isinstance(a["who"], int) or not a["inside"] or not a["best_is_person"] or a["p"] < 0.6:
            continue
        nrep = len(a["reported"])
        if nrep == 0:
            continue
        truth_same = any(o.get("who") == a["who"] for o in a["reported"])
        k = k_at(a["n"])
        if a["held"]:
            if k > nrep:
                fix["held_same_would_report" if truth_same else "held_new_would_report"] += 1
        elif a["report"]:
            if k <= nrep:
                fix["rep_same_would_hold" if truth_same else "rep_new_would_hold"] += 1
print(f"{len(rows)} seeds; criterion score >= {S}, >= {D} m apart, boxes >= {GAP} px apart")
print("pairs seen at once:", pair_kinds)
print("crew estimate at the end (rows: true crew, cols: most men seen at once):")
for crew in sorted({k[0] for k in k_vs}):
    print(f"   crew {crew}: " + "  ".join(f"k={k}:{k_vs.get((crew, k), 0):3d}" for k in range(0, 5)))
print("decisions the crew estimate would flip:")
print(f"   held as same man, k > reported -> report: right (new man) {fix['held_new_would_report']}, wrong (same man) {fix['held_same_would_report']}")
print(f"   reported as new, k <= reported -> hold:   right (repeat) {fix['rep_same_would_hold']}, wrong (new man) {fix['rep_new_would_hold']}")
