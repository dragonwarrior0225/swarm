"""Confirmation of v215 (plan and rule: c40/confirm215.json).  Prints only the progress until every planned flight is done.
  python3 dbg/an1206/read_h3.py        (FORCE=1 to look early: do not)"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm215.json")); h1 = json.load(open("c40/confirm161.json"))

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
    gate = [e for e in (r.get("nlog") or []) if e.get("what") == "gate"]
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=bool(r.get("landed")), score=r.get("score"),
                mode=r.get("mode"), verdicts=r.get("verdicts"), nreads=len(r.get("reads") or []), valid=r.get("valid"))

need = 2 * len(plan["dark_theft"]) + len(plan["dark_empty"]) + len(plan["moon_theft"]) + len(plan["dim_theft"]) + len(plan["day_seeds"])
have = (sum(os.path.exists(f"c40/h3_v215/{s}.json") for k in ("dark_theft", "dark_empty", "moon_theft", "dim_theft") for s in plan[k])
        + sum(os.path.exists(f"c40/h3_v100/{s}.json") for s in plan["dark_theft"]) + sum(os.path.exists(f"c40/h3_v215day/{s}.json") for s in plan["day_seeds"]))
print(f"planned flights finished: {have} of {need}")
if have < need and not os.environ.get("FORCE"):
    sys.exit(0)

def paired(rows):
    d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for b, c in rows], float)
    return d, d.mean(), d.std(ddof=1) / np.sqrt(len(d))

ok = True
# ---- (a) dark
rows = [(res(f"c40/h3_v100/{s}.json"), res(f"c40/h3_v215/{s}.json")) for s in plan["dark_theft"]]
rows = [(b, c) for b, c in rows if b is not None and c is not None]
d, m, se = paired(rows)
fb, fc = collections.Counter(), collections.Counter()
for b, c in rows:
    fb.update(b["fak"]); fc.update(c["fak"])
print(f"\nDARK theft, {len(rows)} new seeds: v100 missed {sum(b['missed'] for b, c in rows)} fa {sum(b['fa'] for b, c in rows)} = {sum(b['missed'] + b['fa'] for b, c in rows)}"
      f" | v215 missed {sum(c['missed'] for b, c in rows)} fa {sum(c['fa'] for b, c in rows)} = {sum(c['missed'] + c['fa'] for b, c in rows)}"
      f" | {m:+.4f} +- {se:.4f} /seed (z {m / se:+.2f}) | better {int((d < 0).sum())} worse {int((d > 0).sum())}")
print(f"   men {sum(b['threats'] for b, c in rows)} | FA kinds v100 {dict(fb)} | v215 {dict(fc)} | v215 flew the night patrol on {sum(c['mode'] == 'night' for b, c in rows)} of {len(rows)}"
      f" | coverage {np.mean([c['cov'] for b, c in rows]):.4f} (min {min(c['cov'] for b, c in rows):.3f}) | not landed {sum(not c['landed'] for b, c in rows)}"
      f" | mean seed score {np.mean([c['score'] for b, c in rows]):.4f} (v100 {np.mean([b['score'] for b, c in rows]):.4f})")
old = [(res(f"c40/h1_v100/{s}.json"), res(f"c40/h1_v213/{s}.json")) for s in h1["dark_theft_fresh"]]
old = [(b, c) for b, c in old if b is not None and c is not None]
dp, mp, sep = paired(rows + old)
print(f"   pooled with h1's {len(old)} dark seeds (v213): {mp:+.4f} +- {sep:.4f} /seed (z {mp / sep:+.2f}) -> {80.4 * mp:+.1f} +- {80.4 * sep:.1f} mistakes per 2000 seeds")
a_ok = m < 0 and mp <= -2 * sep
ok &= a_ok
all_landed = all(c["landed"] for b, c in rows)
# ---- (b) dark empties
er = [res(f"c40/h3_v215/{s}.json") for s in plan["dark_empty"]]
er = [c for c in er if c is not None]
efa = sum(c["fa"] for c in er); ek = collections.Counter()
for c in er:
    ek.update(c["fak"])
print(f"\nDARK empties, {len(er)} seeds: v215 false alarms {efa} {dict(ek)} | night patrol on {sum(c['mode'] == 'night' for c in er)} | coverage {np.mean([c['cov'] for c in er]):.4f}"
      f" | not landed {sum(not c['landed'] for c in er)} | mean seed score {np.mean([c['score'] for c in er]):.4f}")
b_ok = efa <= 2
ok &= b_ok
all_landed &= all(c["landed"] for c in er)
# ---- (c) non-dark sanity
c_ok = True
for name, key in (("moonlit", "moon_theft"), ("dim", "dim_theft")):
    rr = [(res(f"c40/{plan['v100_dir'][s]}/{s}.json") if s in plan["v100_dir"] else res(f"c40/h1_v100/{s}.json"), res(f"c40/h3_v215/{s}.json")) for s in plan[key]]
    rr = [(b, c) for b, c in rr if b is not None and c is not None]
    d2, m2, se2 = paired(rr)
    same = sum(1 for b, c in rr if b["missed"] == c["missed"] and b["fa"] == c["fa"])
    print(f"\n{name} sanity, {len(rr)} seeds: v100 {sum(b['missed'] + b['fa'] for b, c in rr)} mistakes | v215 {sum(c['missed'] + c['fa'] for b, c in rr)} | {m2:+.4f} +- {se2:.4f} /seed (z {m2 / max(se2, 1e-9):+.2f})"
          f" | legacy path on {sum(c['mode'] == 'legacy' for b, c in rr)} of {len(rr)} (night patrol on {sum(c['mode'] == 'night' for b, c in rr)}) | same result as v100 on {same} seeds | not landed {sum(not c['landed'] for b, c in rr)}")
    c_ok &= m2 <= 2 * se2
    all_landed &= all(c["landed"] for b, c in rr)
dd = [(res(f"c40/a100/{s}.json"), res(f"c40/h3_v215day/{s}.json")) for s in plan["day_seeds"]]
same_day = sum(1 for b, c in dd if b is not None and c is not None and b["verdicts"] == c["verdicts"] and b["valid"] == c["valid"])
print(f"\nday identity: {same_day} of {len(dd)} seeds give v100's verdicts")
c_ok &= same_day == len(dd)
ok &= c_ok and all_landed
total = 80.4 * mp + 120.6 * (efa / max(1, len(er)))
print(f"\n=> expected change: {total:+.1f} mistakes per 2000 seeds (dark theft pooled {80.4 * mp:+.1f}, dark empties {120.6 * efa / max(1, len(er)):+.1f}); x5 about {-total * 0.0025:+.3f}")
print(f"=> SHIP RULE: (a) dark {'ok' if a_ok else 'FAIL'}  (b) empties {'ok' if b_ok else 'FAIL'}  (c) non-dark + day {'ok' if c_ok else 'FAIL'}  (d) all landed {'ok' if all_landed else 'FAIL'}  ==> {'PASS' if ok else 'FAIL'}")
