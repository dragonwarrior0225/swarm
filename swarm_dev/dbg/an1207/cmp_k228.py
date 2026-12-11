"""Read-out of the mop-up check (c40/confirm228.json): v228 against v223 on the same seeds.   python3 dbg/an1207/cmp_k228.py"""
import json, os
import numpy as np
P = json.load(open("/root/swarm_dev/c40/confirm228.json"))
tot = {}
for kind, d3, d8 in (("empty", "k223_e", "k228_e"), ("theft", "k223_t", "k228_t")):
    rows = []; missing = 0
    for s in P["seeds"][kind]:
        fa, fb = f"/root/swarm_dev/c40/{d3}/{s}.json", f"/root/swarm_dev/c40/{d8}/{s}.json"
        if not (os.path.exists(fa) and os.path.exists(fb)):
            missing += 1; continue
        a, b = json.load(open(fa)), json.load(open(fb))
        t_land = (b.get("nframes") or [{"t": float("nan")}])[-1]["t"]
        mopped = any(isinstance(e, dict) and e.get("what") == "mop" for e in (b.get("nlog") or []))
        rows.append(dict(ma=a["missed"] + a["fa"], mb=b["missed"] + b["fa"], faa=a["fa"], fab=b["fa"], ca=a["coverage"], cb=b["coverage"], sa=a["score"], sb=b["score"],
                         landed=bool(b["landed"]) and b["end"] == "landed", t=t_land, same=a["verdicts"] == b["verdicts"], mopped=mopped,
                         night_mode=b.get("mode") == "night"))
    n = len(rows)
    if not n:
        print(kind, "no pairs yet"); continue
    g = lambda k: np.array([r[k] for r in rows], dtype=float)
    print(f"{kind}: pairs {n} (missing {missing}) | all landed {all(r['landed'] for r in rows)} | latest landing {np.nanmax(g('t')):.0f} s | mop-up ran in {int(g('mopped').sum())}"
          f" | verdict lists equal in {int(g('same').sum())}")
    print(f"     mistakes v223 {int(g('ma').sum())} -> v228 {int(g('mb').sum())} | false alarms {int(g('faa').sum())} -> {int(g('fab').sum())}"
          f" | coverage {g('ca').mean():.4f} -> {g('cb').mean():.4f} ({g('cb').mean() - g('ca').mean():+.4f}) | seed score {g('sa').mean():.4f} -> {g('sb').mean():.4f} ({g('sb').mean() - g('sa').mean():+.4f})")
    tot[kind] = rows
if len(tot) == 2:
    e, t = tot["empty"], tot["theft"]
    a = all(r["landed"] and r["t"] <= 382.0 for r in e + t)
    b = sum(r["mb"] for r in e + t) <= sum(r["ma"] for r in e + t) and sum(r["fab"] for r in e) <= sum(r["faa"] for r in e)
    c = (np.mean([r["cb"] - r["ca"] for r in e]) >= 0.003) and (np.mean([r["cb"] - r["ca"] for r in t]) >= 0.0)
    print(f"rule (a) landings {a} | (b) mistakes {b} | (c) coverage {c} | (d) timing: run dbg/time_agent.py | flights only: {'PASS' if a and b and c else 'FAIL'}")
