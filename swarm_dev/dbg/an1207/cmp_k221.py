"""Read-out of the v221 confirmation (c40/confirm221.json).   python3 dbg/an1207/cmp_k221.py [1|2] [--partial]
Stage 1: 420 fresh night theft seeds (v221 and v215) + 180 empty nights (v221). Stage 2 adds 280 theft seeds."""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
stage = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
partial = "--partial" in sys.argv
plan = json.load(open("c40/confirm221.json"))
theft = plan["stage1_theft"] + (plan["stage2_theft"] if stage >= 2 else [])
empty = plan["stage1_empty"]


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid), sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


rows, not_landed, modes = [], [], collections.Counter()
for s in theft:
    c, b = load(f"c40/k221_t/{s}.json"), load(f"c40/k215_t/{s}.json")
    if c is None or b is None:
        continue
    mc, fc = mist(c); mb, fb = mist(b)
    rows.append(dict(seed=s, cand=mc + fc, base=mb + fb, mc=mc, fc=fc, mb=mb, fb=fb, men=int(c["threats"]), dark=b.get("mode") == "night",
                     sc=float(c.get("score", 0.0)), sb=float(b.get("score", 0.0)), p99=float(c.get("act_ms_p99", 0.0)), mx=float(c.get("act_ms_max", 0.0))))
    modes[(c.get("mode"), b.get("mode"))] += 1
    if not c.get("landed") or c.get("end") != "landed":
        not_landed.append((s[:12], c.get("end")))
erows = []
for s in empty:
    c = load(f"c40/k221_e/{s}.json")
    if c is None:
        continue
    erows.append(dict(seed=s, fa=sum(mist(c)), sc=float(c.get("score", 0.0)), mode=c.get("mode"), threats=int(c["threats"])))
    if not c.get("landed") or c.get("end") != "landed":
        not_landed.append((s[:12], c.get("end")))
print(f"stage {stage}: theft seeds with both flights {len(rows)} of {len(theft)} | empty nights flown {len(erows)} of {len(empty)}")
if (len(rows) < len(theft) or len(erows) < len(empty)) and not partial:
    print("NOT COMPLETE - the rule says: read only when complete (use --partial for a progress look that decides nothing)")
    sys.exit(0)


def line(name, sel):
    if not sel:
        return
    d = np.array([r["cand"] - r["base"] for r in sel], dtype=float)
    se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else float("nan")
    print(f"  {name:22s} seeds {len(sel):4d} men {sum(r['men'] for r in sel):4d} | v215 missed {sum(r['mb'] for r in sel):3d} FA {sum(r['fb'] for r in sel):3d} = {sum(r['base'] for r in sel):3d} ({np.mean([r['base'] for r in sel]):.3f}/seed)"
          f" | v221 missed {sum(r['mc'] for r in sel):3d} FA {sum(r['fc'] for r in sel):3d} = {sum(r['cand'] for r in sel):3d} ({np.mean([r['cand'] for r in sel]):.3f}/seed)"
          f" | difference {d.mean():+.4f} +- {se:.4f} per seed, z {d.mean() / se if se > 0 else float('nan'):+.2f}")


line("ALL theft nights", rows)
line("dark (v215 stood off)", [r for r in rows if r["dark"]])
line("dim/moonlit", [r for r in rows if not r["dark"]])
for n in (1, 2, 3, 4, 5):
    line(f"crew of {n}", [r for r in rows if r["men"] == n])
print("  modes (v221, v215):", dict(modes))
fa = sum(r["fa"] for r in erows)
print(f"  empty nights: v221 false alarms {fa} on {len(erows)} seeds | flew the night patrol on {sum(r['mode'] == 'night' for r in erows)} | seeds with threats (must be 0): {sum(r['threats'] > 0 for r in erows)}")
print(f"  flights not landed or ended otherwise: {len(not_landed)} {not_landed[:6]}")
if rows:
    d = np.array([r["cand"] - r["base"] for r in rows], dtype=float)
    z = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
    per2000 = 400.0 * d.mean() + 600.0 * (fa / max(1, len(erows)))
    print(f"  per 2000 seeds (400 theft nights, 600 empty nights; empties against 0 for v215): {per2000:+.1f} mistakes, about {-0.0025 * per2000:+.3f} score")
    print(f"  seed score (plain mean) theft nights: v215 {np.mean([r['sb'] for r in rows]):.4f} -> v221 {np.mean([r['sc'] for r in rows]):.4f} | empties v221 {np.mean([r['sc'] for r in erows]) if erows else float('nan'):.4f}")
    print(f"  act ms under load: p99 median {np.median([r['p99'] for r in rows]):.0f}, worst max {max(r['mx'] for r in rows):.0f}")
    if not partial:
        ok = z <= -2.18 and fa <= 2 and not not_landed
        print("  RULE:", "SHIP (pending the quiet-machine timing check)" if ok else ("STOP: difference is not negative" if d.mean() >= 0 and stage == 1 else ("not decisive at this stage" if stage == 1 else "v215 stays")),
              f"(z {z:+.2f} against -2.18, empties FA {fa} against 2)")
