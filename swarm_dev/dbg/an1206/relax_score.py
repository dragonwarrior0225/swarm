"""Offline: what a lower report score would add to a night-patrol run, from its frame logs (collect202).
A figure blocked ONLY by its score ('score' in the log) with score >= T, on a track with at least K earlier frames at
>= T - 0.05, passing the other box checks we can redo (size, edge, dog score, height in metres, surely inside).
Judged against the truth boxes of that frame.
  python3 dbg/an1206/relax_score.py DIR T K [MIN_PX]"""
import json, glob, os, sys, collections
D, T, K = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
MINPX = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
C = collections.Counter(); seeds = 0; per_seed_fa = collections.Counter()
for f in sorted(glob.glob(f"/root/swarm_dev/c40/{D}/*.json")):
    try: r = json.load(open(f))
    except Exception: continue
    if r.get("mode") != "night": continue
    seeds += 1
    rep_t = {}
    for q in r["truth_reports"]:
        if q["verdict"] == "valid" and q.get("who"): rep_t[q["who"]["thief"]] = q["t"]
    tf = {x["t"]: x for x in r["tframes"]}
    hist = collections.defaultdict(list)      # track id -> scores so far
    done_tracks = set(); gained = set()
    for a in r["nframes"]:
        labs = (tf.get(a["t"]) or {}).get("labs", [])
        for d in a["dets"]:
            c, s, x0, y0, x1, y1, px, py, rng, tid, other, why, hm, inb, lo, hi = d[:16]
            if c != 0: continue
            prev = hist[tid]
            ok = (why == "score" and s >= T and sum(1 for v in prev if v >= T - 0.05) >= K and y1 - y0 >= MINPX and other <= 0.1
                  and 1.3 <= hm <= 2.15 and lo >= 0.5 and not (x0 < 3 or y0 < 3 or x1 > 637 or y1 > 509)
                  and not any(q is not d and iou(q[2:6], d[2:6]) > 0.15 for q in a["dets"]))
            prev.append(s)
            if not ok or tid in done_tracks: continue
            done_tracks.add(tid)
            best = max(labs, key=lambda l: iou(l[2:6], d[2:6]), default=None)
            v = iou(best[2:6], d[2:6]) if best is not None else 0.0
            if best is None or v < 0.5:
                near = best is not None and v >= 0.2
                C["bad box on a thief (no_object)" if near and best[0] == "thief" else "on nothing / a dog loosely (no_object)"] += 1; per_seed_fa[os.path.basename(f)] += 1
            elif best[0] == "dog":
                C["a dog (wrong_class)"] += 1; per_seed_fa[os.path.basename(f)] += 1
            elif not best[6]:
                C["thief still outside (not_threat)"] += 1; per_seed_fa[os.path.basename(f)] += 1
            else:
                k = best[1]
                if k in rep_t and rep_t[k] <= a["t"]: C["thief already reported (repeat unless held)"] += 1
                elif k in gained: C["thief already gained by this rule (repeat unless held)"] += 1
                elif k in rep_t: C["thief reported later anyway (earlier report)"] += 1; gained.add(k)
                else: C["THIEF NEVER REPORTED -> gained"] += 1; gained.add(k)
print(f"{D}: {seeds} night-mode seeds | T {T} K {K} min px {MINPX}")
for k, v in C.most_common(): print(f"   {v:4d} {k}")
