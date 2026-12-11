"""Read-out of the crew-watch confirmation (c40/confirm1208.json).   python3 dbg/an1208/cmp_conf1208.py 1|2 [--partial]
Flights: candidate c40/conf_cand_t (theft) and c40/conf_cand_e (empty), baseline v228 c40/conf_base_t."""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
stage = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
partial = "--partial" in sys.argv
plan = json.load(open("c40/confirm1208.json"))
W = {int(k): v for k, v in plan["weights_crew"].items()}
theft = {int(k): list(v) for k, v in plan["stage1_theft"].items()}
if stage >= 2:
    for k, v in plan["stage2_theft"].items():
        theft[int(k)] += v


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid), sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


rows, missing, bad = [], 0, []
for k, seeds in theft.items():
    for s in seeds:
        c, b = load(f"c40/conf_cand_t/{s}.json"), load(f"c40/conf_base_t/{s}.json")
        if c is None or b is None:
            missing += 1
            continue
        if int(c["threats"]) != k:
            print("crew size mismatch", s, k, c["threats"])
        mc, fc = mist(c); mb, fb = mist(b)
        rows.append(dict(k=k, c=mc + fc, b=mb + fb, mc=mc, fc=fc, mb=mb, fb=fb, sc=float(c["score"]), sb=float(b["score"]),
                         cc=float(c["coverage"]), cb=float(b["coverage"])))
        if not c.get("landed") or c.get("end") != "landed":
            bad.append((s[:12], c.get("end")))
erows = []
for s in plan["empty"]:
    c = load(f"c40/conf_cand_e/{s}.json")
    if c is None:
        missing += 1
        continue
    erows.append(dict(fa=sum(mist(c)), sc=float(c["score"]), threats=int(c["threats"])))
    if not c.get("landed") or c.get("end") != "landed":
        bad.append((s[:12], c.get("end")))
n_want = sum(len(v) for v in theft.values()) + len(plan["empty"])
print(f"stage {stage}: theft pairs {len(rows)}, empty nights {len(erows)}, missing {missing} of {n_want}")
if missing and not partial:
    print("NOT COMPLETE - the rule says: read only when complete (use --partial for a progress look that decides nothing)")
    sys.exit(0)
m_tot = v_tot = s_tot = sv_tot = 0.0
for k in sorted(W):
    sel = [r for r in rows if r["k"] == k]
    if not sel:
        continue
    d = np.array([r["c"] - r["b"] for r in sel], float)
    se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0.0
    ds = np.array([r["sc"] - r["sb"] for r in sel], float)
    print(f"  crew {k}: nights {len(sel):3d} | v228 {sum(r['mb'] for r in sel):3d} missed + {sum(r['fb'] for r in sel):2d} FA = {sum(r['b'] for r in sel):3d}"
          f" | cand {sum(r['mc'] for r in sel):3d} + {sum(r['fc'] for r in sel):2d} = {sum(r['c'] for r in sel):3d} | diff {d.mean():+.3f} +- {se:.3f}/night"
          f" | coverage {np.mean([r['cb'] for r in sel]):.3f} -> {np.mean([r['cc'] for r in sel]):.3f} | seed score {np.mean([r['sb'] for r in sel]):.4f} -> {np.mean([r['sc'] for r in sel]):.4f}")
    m_tot += W[k] * d.mean(); v_tot += (W[k] * se) ** 2
    s_tot += W[k] * ds.mean(); sv_tot += (W[k] * (ds.std(ddof=1) / np.sqrt(len(ds)) if len(ds) > 1 else 0.0)) ** 2
se_tot = v_tot ** 0.5
z = m_tot / se_tot if se_tot > 0 else float("nan")
print(f"  RE-WEIGHTED: {400 * m_tot:+.1f} +- {400 * se_tot:.1f} night mistakes per 2000 seeds, z {z:+.2f} (ship bound -2.18)")
print(f"  plain seed score on theft nights (re-weighted): {s_tot:+.4f} +- {sv_tot ** 0.5:.4f} per night -> {s_tot * 400 / 2000:+.4f} of final score"
      f" (includes the detection term); mistakes alone {-0.00245 * 400 * m_tot:+.4f}")
print(f"  empty nights: false alarms {sum(r['fa'] for r in erows)} on {len(erows)} | seeds with threats (must be 0): {sum(1 for r in erows if r['threats'])}"
      f" | seed score {np.mean([r['sc'] for r in erows]) if erows else float('nan'):.4f}")
print(f"  flights not landed or ended otherwise: {len(bad)} {bad[:5]}")
fa_ok = sum(r["fa"] for r in erows) <= 2
if stage == 1:
    verdict = "SHIP (pending timing)" if (z <= -2.18 and fa_ok and not bad) else ("STOP" if m_tot >= 0 else "STAGE 2")
else:
    verdict = "SHIP (pending timing)" if (z <= -2.18 and fa_ok and not bad) else "NO SHIP"
print("  RULE:", verdict)
