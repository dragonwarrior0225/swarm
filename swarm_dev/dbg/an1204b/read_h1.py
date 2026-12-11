"""Hold-out test of pkg/v161 against v100 (plan and rule: c40/confirm161.json).  Prints only the progress until every planned
flight has finished (FORCE=1 to look early: do not).
  python3 dbg/an1204b/read_h1.py"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm161.json")); W = plan["weights"]
TAG = sys.argv[1] if len(sys.argv) > 1 else "v161"        # python3 read_h1.py [v161 | v163 [v161]]: with a second tag also the paired
OTHER = sys.argv[2] if len(sys.argv) > 2 else None           # difference TAG - OTHER on the same seeds
CAND, BASE = f"c40/h1_{TAG}", "c40/h1_v100"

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
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=bool(r.get("landed")),
                errors=len(r.get("errors") or []), score=r.get("score"), p99=r.get("act_ms_p99"))

strata = [("dark", plan["dark_theft_fresh"], lambda s: f"{BASE}/{s}.json"),
          ("dim", plan["dim_theft_fresh"], lambda s: f"{BASE}/{s}.json"),
          ("moon", plan["moon_theft_dev"], lambda s: f"c40/{plan['v100_dir'][s]}/{s}.json")]
empties = [("dark_empty", plan["dark_empty_fresh"]), ("dim_empty", plan["dim_empty_fresh"]), ("moon_empty", plan["moon_empty_dev"] + plan["moon_empty_fresh"])]
need = sum(len(s) for _, s, _ in strata) + sum(len(s) for _, s in empties) + len(plan["dark_theft_fresh"]) + len(plan["dim_theft_fresh"])
have = (sum(os.path.exists(f"{CAND}/{s}.json") for _, sl, _ in strata for s in sl) + sum(os.path.exists(f"{CAND}/{s}.json") for _, sl in empties for s in sl)
        + sum(os.path.exists(f"{BASE}/{s}.json") for k in ("dark_theft_fresh", "dim_theft_fresh") for s in plan[k]))
print(f"planned flights finished: {have} of {need}")
if have < need and not os.environ.get("FORCE"):
    sys.exit(0)
total, var = 0.0, 0.0
for name, seeds, base_of in strata:
    rows = [(res(base_of(s)), res(f"{CAND}/{s}.json")) for s in seeds]
    rows = [(b, c) for b, c in rows if b is not None and c is not None]
    n = len(rows)
    d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for b, c in rows], float)
    se = d.std(ddof=1) / np.sqrt(n)
    fb, fc = collections.Counter(), collections.Counter()
    for b, c in rows:
        fb.update(b["fak"]); fc.update(c["fak"])
    print(f"\n{name} theft: seeds {len(seeds)} (flown by both {n}) | v100 missed {sum(b['missed'] for b, c in rows)} fa {sum(b['fa'] for b, c in rows)} = {sum(b['missed'] + b['fa'] for b, c in rows)}"
          f" | {TAG} missed {sum(c['missed'] for b, c in rows)} fa {sum(c['fa'] for b, c in rows)} = {sum(c['missed'] + c['fa'] for b, c in rows)}"
          f" | diff {int(d.sum()):+d}  {d.mean():+.4f} +- {se:.4f} /seed (z {d.mean() / max(se, 1e-9):+.2f}) | better {int((d < 0).sum())} worse {int((d > 0).sum())}")
    print(f"   men {sum(b['threats'] for b, c in rows)} | FA kinds v100 {dict(fb)} | {TAG} {dict(fc)}")
    print(f"   {TAG}: coverage mean {np.mean([c['cov'] for b, c in rows]):.4f} (v100 {np.mean([b['cov'] for b, c in rows]):.4f}) min {min(c['cov'] for b, c in rows):.3f}"
          f" | not landed {sum(not c['landed'] for b, c in rows)} (v100 {sum(not b['landed'] for b, c in rows)}) | agent errors {sum(c['errors'] > 0 for b, c in rows)}"
          f" | mean seed score {np.mean([c['score'] for b, c in rows]):.4f} (v100 {np.mean([b['score'] for b, c in rows]):.4f})")
    print(f"   -> {W[name] * d.mean():+.2f} +- {W[name] * se:.2f} mistakes per 2000 seeds (weight {W[name]})")
    total += W[name] * d.mean(); var += (W[name] * se) ** 2
fa_all = 0
for name, seeds in empties:
    rows = [(s, res(f"{CAND}/{s}.json")) for s in seeds]
    rows = [(s, c) for s, c in rows if c is not None]
    n = len(rows)
    base = [res(f"c40/{plan['v100_dir'][s]}/{s}.json") if s in plan["v100_dir"] else None for s, c in rows]
    d = np.array([c["fa"] - (b["fa"] if b is not None else 0) for (s, c), b in zip(rows, base)], float)
    se = d.std(ddof=1) / np.sqrt(n)
    fk = collections.Counter()
    for s, c in rows:
        fk.update(c["fak"])
    fa_all += sum(c["fa"] for s, c in rows)
    print(f"\n{name}: seeds {len(seeds)} (flown {n}) | {TAG} false alarms {sum(c['fa'] for s, c in rows)} {dict(fk)} | v100 (where flown, {sum(b is not None for b in base)}) {sum(b['fa'] for b in base if b is not None)}"
          f" | coverage mean {np.mean([c['cov'] for s, c in rows]):.4f} | not landed {sum(not c['landed'] for s, c in rows)} | errors {sum(c['errors'] > 0 for s, c in rows)}"
          f" | mean seed score {np.mean([c['score'] for s, c in rows]):.4f}")
    print(f"   -> {W[name] * d.mean():+.2f} +- {W[name] * se:.2f} mistakes per 2000 seeds (weight {W[name]})")
    total += W[name] * d.mean(); var += (W[name] * se) ** 2
if OTHER:
    t2, v2 = 0.0, 0.0
    for name, seeds in [(n_, s_) for n_, s_, _ in strata] + empties:
        rows = [(res(f"c40/h1_{OTHER}/{s}.json"), res(f"{CAND}/{s}.json")) for s in seeds]
        rows = [(b, c) for b, c in rows if b is not None and c is not None]
        d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for b, c in rows], float)
        se_ = d.std(ddof=1) / np.sqrt(len(d))
        print(f"   {TAG} - {OTHER} on {name}: n {len(rows)} | {OTHER} {sum(b['missed'] + b['fa'] for b, c in rows)} -> {TAG} {sum(c['missed'] + c['fa'] for b, c in rows)} | {d.mean():+.4f} +- {se_:.4f} /seed"
              f" | seeds changed {int((d != 0).sum())} (better {int((d < 0).sum())} worse {int((d > 0).sum())}) -> {W[name] * d.mean():+.2f} +- {W[name] * se_:.2f} per 2000")
        t2 += W[name] * d.mean(); v2 += (W[name] * se_) ** 2
    print(f"=> {TAG} - {OTHER}: {t2:+.1f} +- {np.sqrt(v2):.1f} mistakes per 2000 seeds (z {t2 / max(np.sqrt(v2), 1e-9):+.2f})")
se = float(np.sqrt(var))
print(f"\n=> TOTAL change per 2000 seeds: {total:+.1f} +- {se:.1f} mistakes (z {total / max(se, 1e-9):+.2f});  x5 change {-total * 5 / 2000 * 0.975:+.4f} +- {se * 5 / 2000 * 0.975:.4f}")
print(f"=> false alarms on all empties: {fa_all}  |  SHIP RULE (total <= -2 se and empties FA <= 2): {'PASS' if total <= -2 * se and fa_all <= 2 else 'FAIL'}")
