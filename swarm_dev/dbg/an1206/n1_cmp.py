"""Night-patrol development runs on the N1 set (c40/devN1.json) against v100's own logs.
  python3 dbg/an1206/n1_cmp.py n1_v208 [n1_other ...]        (v = per missed man detail: add V=1 in the environment)"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/devN1.json")); VD = plan["v100_dir"]; CLS = plan["cls"]
W = dict(dark=80.4, dim=80.2, moon=239.4)

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0

def load(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    return r if "truth_reports" in r else None

def mistakes(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    th = int(r.get("threats") or 0)
    fa = collections.Counter(q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid")
    return th - len(valid), fa, valid

def blockers(r, valid):
    """Per missed man of a night-patrol run: what stood between him and a report, on the frames that showed him inside."""
    out = []
    nf = {x["t"]: x for x in r.get("nframes") or []}
    for k in range(int(r["threats"])):
        if k in valid:
            continue
        why = collections.Counter(); px = []
        for fr in r.get("tframes") or []:
            lab = [l for l in fr["labs"] if l[0] == "thief" and l[1] == k]
            if not lab or not lab[0][6]:
                continue
            l = lab[0]; px.append(l[5] - l[3])
            a = nf.get(fr["t"]); det = None
            if a:
                best = max(a["dets"], key=lambda d: iou(d[2:6], l[2:6]), default=None)
                if best is not None and iou(best[2:6], l[2:6]) >= 0.5:
                    det = best
            why["not detected"] += det is None
            if det is not None:
                why[det[11] if det[11] else "taken for a reported man"] += 1
        st = r["stages"].get(str(k), {})
        if sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0:
            out.append("never inside"); continue
        if not px:
            out.append("never in a frame"); continue
        big = [w for w in why if w != "not detected"]
        # the reason on most of the frames that found him; "not detected" only if he was hardly ever found
        found = sum(why[w] for w in big)
        if found < 4:
            out.append("not detected (median %d px)" % int(np.median(px)))
        else:
            out.append(max(big, key=lambda w: why[w]))
    return out

for D in sys.argv[1:]:
    print(f"===== {D}")
    total, var = 0.0, 0.0
    allb = collections.Counter()
    for c in ("dark", "dim", "moon"):
        seeds = [s for s in plan["theft"] if CLS[s] == c]
        rows = [(load(f"c40/{VD[s]}/{s}.json"), load(f"c40/{D}/{s}.json")) for s in seeds]
        rows = [(b, a) for b, a in rows if b is not None and a is not None]
        if len(rows) < 2:
            print(f"{c}: {len(rows)} of {len(seeds)} flown"); continue
        d = []; mb = fb = mc = fc = men = 0; kb, kc = collections.Counter(), collections.Counter(); bl = collections.Counter()
        cov = []; landed = 0; night_mode = 0; score = []; score_b = []
        for b, a in rows:
            m0, f0, _ = mistakes(b); m1, f1, v1 = mistakes(a)
            d.append(m1 + sum(f1.values()) - m0 - sum(f0.values()))
            mb += m0; fb += sum(f0.values()); mc += m1; fc += sum(f1.values()); kb.update(f0); kc.update(f1); men += int(a["threats"])
            cov.append(a["coverage"]); landed += bool(a["landed"]); night_mode += a.get("mode") == "night"; score.append(a["score"]); score_b.append(b["score"])
            bl.update(blockers(a, v1))
        d = np.array(d, float); se = d.std(ddof=1) / np.sqrt(len(d))
        print(f"{c:5s} n {len(rows):3d}/{len(seeds)} men {men:3d} | v100 missed {mb:3d} fa {fb:2d} {dict(kb)} | cand missed {mc:3d} fa {fc:2d} {dict(kc)} | diff {int(d.sum()):+d} {d.mean():+.3f} +- {se:.3f}"
              f" (z {d.mean() / max(se, 1e-9):+.1f}) better {int((d < 0).sum())} worse {int((d > 0).sum())} -> {W[c] * d.mean():+.1f} +- {W[c] * se:.1f} per 2000")
        print(f"      coverage {np.mean(cov):.4f} (min {min(cov):.3f}) | landed {landed}/{len(rows)} | night mode {night_mode} | seed score {np.mean(score):.4f} (v100 {np.mean(score_b):.4f}) | missed because: {dict(bl.most_common())}")
        total += W[c] * d.mean(); var += (W[c] * se) ** 2; allb.update(bl)
    rows = [(load(f"c40/{VD[s]}/{s}.json"), load(f"c40/{D}/{s}.json")) for s in plan["empty"]]
    rows = [(b, a) for b, a in rows if b is not None and a is not None]
    if rows:
        fa = [sum(mistakes(a)[1].values()) for b, a in rows]; fk = collections.Counter()
        for b, a in rows: fk.update(mistakes(a)[1])
        p = np.mean(fa); se = np.std(fa, ddof=1) / np.sqrt(len(fa)) if len(fa) > 1 else 0.0
        print(f"empty n {len(rows):3d}/{len(plan['empty'])} | cand false alarms {int(sum(fa))} {dict(fk)} | coverage {np.mean([a['coverage'] for b, a in rows]):.4f} (min {min(a['coverage'] for b, a in rows):.3f})"
              f" | landed {sum(bool(a['landed']) for b, a in rows)}/{len(rows)} | seed score {np.mean([a['score'] for b, a in rows]):.4f} (v100 {np.mean([b['score'] for b, a in rows]):.4f}) -> {600 * p:+.1f} +- {600 * se:.1f} per 2000")
        total += 600 * p; var += (600 * se) ** 2
    print(f"=> NIGHT TOTAL {total:+.1f} +- {np.sqrt(var):.1f} mistakes per 2000 seeds (v100 makes ~100 of its 159 at night) | all misses because: {dict(allb.most_common())}")
