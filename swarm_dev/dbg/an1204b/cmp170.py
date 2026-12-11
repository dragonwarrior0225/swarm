"""Development comparison for the late single-pass line: a candidate run (c40/<DIR>) against v100's own logs on the
seeds of c40/dev170.json, by group, with the natural-mix total per 2000 seeds.
  python3 dbg/an1204b/cmp170.py d170_a [d170_b ...]"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/dev170.json")); S = plan["sets"]; VD = plan["v100_dir"]
W = dict(day=400.0, dark=80.4, dim=80.2, moon=239.4, day_empty=600.0, night_empty=600.0)

def res(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    if "truth_reports" not in r:
        return None
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    th = int(r.get("threats") or 0)
    fa = collections.Counter(q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid")
    miss = collections.Counter()
    for k, st in (r.get("stages") or {}).items():
        k = int(k)
        if k in valid:
            continue
        inside = sum(c for s2, c in st.items() if not s2.startswith("out:"))
        reads = [x for x in r["reads"] if x.get("true") == k]
        ran = any("run" in s2 for s2 in st); hid = any("hide" in s2 for s2 in st)
        if inside == 0: c = "never inside while flying"
        elif not reads: c = "never zoomed" + (" (ran)" if ran else " (hid)" if hid else "")
        elif any(isinstance(x.get("who"), int) for x in reads if x.get("inside") is not False): c = "held"
        elif any(x.get("unsure") for x in reads): c = "unsure"
        elif any(x.get("partial") for x in reads): c = "partial"
        elif any(x.get("deferred") for x in reads) or all(x.get("inside") is False for x in reads): c = "fence"
        else: c = "not confirmed" + (" (ran)" if ran else " (hid)" if hid else "")
        miss[c] += 1
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, missk=miss, cov=r.get("coverage"), landed=bool(r.get("landed")), end=r.get("end"),
                errors=len(r.get("errors") or []), score=r.get("score"), zooms=len(r.get("reads", [])))

for D in sys.argv[1:]:
    print(f"===== {D}")
    total, var = 0.0, 0.0
    for g in ("day", "dark", "dim", "moon", "day_empty", "night_empty"):
        rows = [(res(f"c40/{VD[s]}/{s}.json"), res(f"c40/{D}/{s}.json")) for s in S[g]]
        rows = [(b, c) for b, c in rows if b is not None and c is not None]
        n = len(rows)
        if n < 2:
            print(f"{g}: {n} of {len(S[g])} flown"); continue
        d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for b, c in rows], float)
        se = d.std(ddof=1) / np.sqrt(n)
        fb, fc, mb, mc = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
        for b, c in rows:
            fb.update(b["fak"]); fc.update(c["fak"]); mb.update(b["missk"]); mc.update(c["missk"])
        print(f"{g:11s} n {n:3d}/{len(S[g])} | v100 missed {sum(b['missed'] for b, c in rows):3d} fa {sum(b['fa'] for b, c in rows):2d} | cand missed {sum(c['missed'] for b, c in rows):3d} fa {sum(c['fa'] for b, c in rows):2d}"
              f" | diff {int(d.sum()):+d} {d.mean():+.3f} +- {se:.3f} (z {d.mean() / max(se, 1e-9):+.1f}) | better {int((d < 0).sum())} worse {int((d > 0).sum())}"
              f" -> {W[g] * d.mean():+.1f} +- {W[g] * se:.1f} per 2000")
        print(f"      cand: coverage mean {np.mean([c['cov'] for b, c in rows]):.4f} min {min(c['cov'] for b, c in rows):.3f} (v100 {np.mean([b['cov'] for b, c in rows]):.4f}) | ends {dict(collections.Counter(c['end'] for b, c in rows))}"
              f" | errors {sum(c['errors'] > 0 for b, c in rows)} | mean seed score {np.mean([c['score'] for b, c in rows]):.4f} (v100 {np.mean([b['score'] for b, c in rows]):.4f}) | close-ups {np.mean([c['zooms'] for b, c in rows]):.1f} (v100 {np.mean([b['zooms'] for b, c in rows]):.1f})")
        if not g.endswith("empty"):
            print(f"      FA   v100 {dict(fb)} | cand {dict(fc)}")
            print(f"      miss v100 {dict(mb.most_common())}")
            print(f"      miss cand {dict(mc.most_common())}")
        total += W[g] * d.mean(); var += (W[g] * se) ** 2
    print(f"=> TOTAL {total:+.1f} +- {np.sqrt(var):.1f} mistakes per 2000 seeds (z {total / max(np.sqrt(var), 1e-9):+.2f})  [v100 makes ~159]")
