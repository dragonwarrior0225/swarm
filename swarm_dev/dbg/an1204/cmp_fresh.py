"""Confirmation of the dark-night candidate on FRESH seeds (plan c40/confirm151.json; fixed n, plain pairing).
  D: lux < 0.0111     theft: v151 (c40/fd_v151) vs v100 (c40/fd_v100) on the same seeds; empties: v151 only (c40/fde_v151), v100 taken as 0
  B: lux 0.0111-0.016 gate flights (c40/gate_v151) say on which seeds the agent judges the night dark; only those are flown
                      in full (c40/fb_v151, c40/fb_v100, c40/fbe_v151); all other band seeds are identical to v100 (difference 0)
Prints progress only until every planned flight exists, unless FORCE=1.
  python cmp_fresh.py"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm151.json")); W = plan["weights"]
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
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=r.get("landed"), errors=len(r.get("errors") or []),
                p99=r.get("act_ms_p99"), dark=r.get("dark"), night=r.get("night"), end=r.get("end"))
gate = {}
for s in plan["B_theft"] + plan["B_empty"]:
    try:
        gate[s] = bool(json.load(open(f"c40/gate_v151/{s}.json"))["dark"])
    except Exception:
        pass
Bt = [s for s in plan["B_theft"] if gate.get(s)]; Be = [s for s in plan["B_empty"] if gate.get(s)]
need = ([f"c40/fd_v151/{s}.json" for s in plan["D_theft"]] + [f"c40/fd_v100/{s}.json" for s in plan["D_theft"]] + [f"c40/fde_v151/{s}.json" for s in plan["D_empty"]]
        + [f"c40/gate_v151/{s}.json" for s in plan["B_theft"] + plan["B_empty"]]
        + [f"c40/fb_v151/{s}.json" for s in Bt] + [f"c40/fb_v100/{s}.json" for s in Bt] + [f"c40/fbe_v151/{s}.json" for s in Be])
done = sum(os.path.exists(f) for f in need)
print(f"planned flights finished: {done} of {len(need)}   (gates {len(gate)}/400: judged dark {len(Bt)} of {sum(s in gate for s in plan['B_theft'])} theft, {len(Be)} of {sum(s in gate for s in plan['B_empty'])} empty)")
if done < len(need) and not os.environ.get("FORCE"):
    sys.exit(0)
tot, var = 0.0, 0.0
def theft(name, seeds, cdir, bdir, n_all, weight):
    global tot, var
    rows = [(s, res(f"c40/{bdir}/{s}.json"), res(f"c40/{cdir}/{s}.json")) for s in seeds]
    rows = [(s, b, c) for s, b, c in rows if b is not None and c is not None]
    d = np.zeros(n_all)            # seeds not flown (not judged dark) are identical: difference 0
    d[:len(rows)] = [c["missed"] + c["fa"] - b["missed"] - b["fa"] for s, b, c in rows]
    se = d.std(ddof=1) / np.sqrt(n_all)
    bm, cm = sum(b["missed"] for s, b, c in rows), sum(c["missed"] for s, b, c in rows)
    bf, cf = sum(b["fa"] for s, b, c in rows), sum(c["fa"] for s, b, c in rows)
    print(f"\n{name}: seeds {n_all} (flown by both {len(rows)}) | v100 missed {bm} fa {bf} = {bm + bf} | cand missed {cm} fa {cf} = {cm + cf}"
          f" | diff {int(d.sum()):+d}  {d.mean():+.4f} +- {se:.4f} /seed (z {d.mean() / max(se, 1e-9):+.2f}) | better {int((d < 0).sum())} worse {int((d > 0).sum())}")
    for nm, sel in (("lone", lambda b: b["threats"] == 1), ("crew", lambda b: b["threats"] >= 2)):
        rr = [(b, c) for s, b, c in rows if sel(b)]
        if rr:
            print(f"   {nm}: n {len(rr)} | v100 missed {sum(b['missed'] for b, c in rr)} fa {sum(b['fa'] for b, c in rr)} | cand missed {sum(c['missed'] for b, c in rr)} fa {sum(c['fa'] for b, c in rr)}")
    for nm, sel in (("v100-mistake seeds", lambda b: b["missed"] + b["fa"] > 0), ("v100-clean seeds", lambda b: b["missed"] + b["fa"] == 0)):
        rr = [(b, c) for s, b, c in rows if sel(b)]
        if rr:
            print(f"   {nm}: n {len(rr)} | v100 {sum(b['missed'] + b['fa'] for b, c in rr)} -> cand {sum(c['missed'] + c['fa'] for b, c in rr)}")
    fb, fc = collections.Counter(), collections.Counter()
    for s, b, c in rows:
        fb.update(b["fak"]); fc.update(c["fak"])
    cov = np.array([c["cov"] for s, b, c in rows if c["cov"] is not None], float); covb = np.array([b["cov"] for s, b, c in rows if b["cov"] is not None], float)
    print(f"   FA kinds v100 {dict(fb)} | cand {dict(fc)}")
    print(f"   cand: judged dark {sum(bool(c['dark']) for s, b, c in rows)} | coverage mean {cov.mean():.4f} (v100 {covb.mean():.4f}) min {cov.min():.3f} | not landed {sum(not c['landed'] for s, b, c in rows)} (v100 {sum(not b['landed'] for s, b, c in rows)})"
          f" | agent errors {sum(c['errors'] > 0 for s, b, c in rows)} | act p99 ms median {np.median([c['p99'] for s, b, c in rows if c['p99']]):.0f} (v100 {np.median([b['p99'] for s, b, c in rows if b['p99']]):.0f})")
    tot += weight * d.mean(); var += (weight * se) ** 2
    print(f"   -> {weight * d.mean():+.2f} +- {weight * se:.2f} mistakes per 2000 seeds (weight {weight:.1f})")
def empty(name, seeds, cdir, n_all, weight):
    global tot, var
    rows = [(s, res(f"c40/{cdir}/{s}.json")) for s in seeds]
    rows = [(s, c) for s, c in rows if c is not None]
    d = np.zeros(n_all); d[:len(rows)] = [c["fa"] for s, c in rows]
    se = d.std(ddof=1) / np.sqrt(n_all) if d.any() else 1.0 / n_all     # no FA seen: one FA's worth as the uncertainty
    fc = collections.Counter()
    for s, c in rows:
        fc.update(c["fak"])
    print(f"\n{name}: seeds {n_all} (flown {len(rows)}) | cand false alarms {int(d.sum())} {dict(fc)} ({d.mean():.4f} +- {se:.4f} /seed; v100 taken as 0)"
          f" | judged dark {sum(bool(c['dark']) for s, c in rows)} | not landed {sum(not c['landed'] for s, c in rows)} | agent errors {sum(c['errors'] > 0 for s, c in rows)}")
    tot += weight * d.mean(); var += (weight * se) ** 2
    print(f"   -> {weight * d.mean():+.2f} +- {weight * se:.2f} mistakes per 2000 seeds (weight {weight:.1f})")
theft("D theft (lux < 0.0111)", plan["D_theft"], "fd_v151", "fd_v100", len(plan["D_theft"]), W["D_theft"])
empty("D empty (lux < 0.0111)", plan["D_empty"], "fde_v151", len(plan["D_empty"]), W["D_empty"])
theft("B theft (lux 0.0111-0.016)", Bt, "fb_v151", "fb_v100", len(plan["B_theft"]), W["B_theft"])
empty("B empty (lux 0.0111-0.016)", Be, "fbe_v151", len(plan["B_empty"]), W["B_empty"])
se = np.sqrt(var)
print(f"\n=> TOTAL change per 2000 seeds: {tot:+.1f} +- {se:.1f} mistakes (z {tot / se:+.2f});  x5 change {-0.0025 * tot:+.4f} +- {0.0025 * se:.4f}")
