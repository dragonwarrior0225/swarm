"""Paired comparison of a dark-night candidate with v100 on the dark dev seeds (c40/dark_lists.json), all seeds, plain pairing.
  python cmp_dark.py CAND_DIR [CLASS]         CLASS = dark (default) or dim
Prints only the count of finished seeds until the run is complete (fixed n), unless FORCE=1 is set."""
import json, glob, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
D = sys.argv[1]; CLS = sys.argv[2] if len(sys.argv) > 2 else "dark"
L = json.load(open("c40/dark_lists.json"))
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
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=r.get("landed"),
                errors=len(r.get("errors") or []), p99=r.get("act_ms_p99"), score=r.get("score"), reports=len(r["truth_reports"]))
tot_n = len(L[f"{CLS}_theft"]) + len(L[f"{CLS}_empty"])
done = sum(os.path.exists(f"c40/{D}/{s}.json") for s in L[f"{CLS}_theft"] + L[f"{CLS}_empty"])
print(f"{D}: {done} of {tot_n} {CLS} seeds finished")
if done < tot_n and not os.environ.get("FORCE"):
    sys.exit(0)
out = {}
for kind in ("theft", "empty"):
    rows = []
    for s in L[f"{CLS}_{kind}"]:
        c = res(f"c40/{D}/{s}.json"); b = res(f"c40/{L['dir'][s]}/{s}.json")
        if c is None or b is None:
            continue
        rows.append((s, b, c))
    n = len(rows)
    if not n:
        continue
    bm = np.array([b["missed"] + b["fa"] for s, b, c in rows], float); cm = np.array([c["missed"] + c["fa"] for s, b, c in rows], float)
    d = cm - bm
    se = d.std(ddof=1) / np.sqrt(n) if n > 1 else 0.0
    print(f"\n{kind}: n {n} | v100 missed {sum(b['missed'] for s, b, c in rows)} fa {sum(b['fa'] for s, b, c in rows)} = {int(bm.sum())} ({bm.mean():.3f}/seed)"
          f" | cand missed {sum(c['missed'] for s, b, c in rows)} fa {sum(c['fa'] for s, b, c in rows)} = {int(cm.sum())} ({cm.mean():.3f}/seed)"
          f" | diff {int(d.sum()):+d}  {d.mean():+.3f} +- {se:.3f} /seed (z {d.mean() / max(se, 1e-9):+.2f}) | better {int((d < 0).sum())} worse {int((d > 0).sum())}")
    out[kind] = (d.mean(), se, n)
    for name, sel in (("lone", lambda b: b["threats"] == 1), ("crew", lambda b: b["threats"] >= 2)):
        rr = [(b, c) for s, b, c in rows if sel(b)]
        if rr and kind == "theft":
            dd = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for b, c in rr], float)
            print(f"   {name}: n {len(rr)} | v100 missed {sum(b['missed'] for b, c in rr)} fa {sum(b['fa'] for b, c in rr)} | cand missed {sum(c['missed'] for b, c in rr)} fa {sum(c['fa'] for b, c in rr)}"
                  f" | diff {int(dd.sum()):+d} +- {dd.std(ddof=1) * np.sqrt(len(dd)):.1f}")
    # the same split by v100's own result: a re-roll gains on v100's mistake seeds and loses on its clean ones
    for name, sel in (("v100-mistake seeds", lambda b: b["missed"] + b["fa"] > 0), ("v100-clean seeds", lambda b: b["missed"] + b["fa"] == 0)):
        rr = [(b, c) for s, b, c in rows if sel(b)]
        if rr:
            print(f"   {name}: n {len(rr)} | v100 {sum(b['missed'] + b['fa'] for b, c in rr)} -> cand {sum(c['missed'] + c['fa'] for b, c in rr)}")
    fb, fc = collections.Counter(), collections.Counter()
    for s, b, c in rows:
        fb.update(b["fak"]); fc.update(c["fak"])
    print(f"   FA kinds v100 {dict(fb)} | cand {dict(fc)}")
    cov = np.array([c["cov"] for s, b, c in rows if c["cov"] is not None], float)
    print(f"   cand: coverage mean {cov.mean():.4f} min {cov.min():.3f} | not landed {sum(not c['landed'] for s, b, c in rows)} | seeds with agent errors {sum(c['errors'] > 0 for s, b, c in rows)}"
          f" | act p99 ms median {np.median([c['p99'] for s, b, c in rows if c['p99']]):.0f} (v100 {np.median([b['p99'] for s, b, c in rows if b['p99']]):.0f})"
          f" | reports {sum(c['reports'] for s, b, c in rows)} (v100 {sum(b['reports'] for s, b, c in rows)})")
if "theft" in out:
    share = {"dark": 212 / 1102.0, "dim": 221 / 1102.0}[CLS]
    w_t, w_e = 400.0 * share, 600.0 * share
    ch = w_t * out["theft"][0] + (w_e * out["empty"][0] if "empty" in out else 0.0)
    se = np.hypot(w_t * out["theft"][1], w_e * out["empty"][1] if "empty" in out else 0.0)
    print(f"\n=> per 2000 seeds ({CLS} nights only: {w_t:.0f} theft + {w_e:.0f} empty): change {ch:+.1f} +- {se:.1f} mistakes (z {ch / max(se, 1e-9):+.2f}); x5 change {-0.0025 * ch:+.4f}")
