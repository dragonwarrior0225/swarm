"""Dev screen of the crew watch: paired against v228 on the seeds of c40/dev_crew1208.json, by crew size and re-weighted
to theft.py CREW.   python3 dbg/an1208/cmp_dcrew.py [PREFIX] [--partial]"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
pre = next((a for a in sys.argv[1:] if not a.startswith("--")), "c40/dcrew_")
plan = json.load(open("c40/dev_crew1208.json"))
agents = plan["agents"]


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    m = int(r["threats"]) - len(valid)
    f = sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")
    return m, f


res = collections.defaultdict(dict)
for k, seeds in plan["seeds"].items():
    for s in seeds:
        for a in agents:
            r = load(f"{pre}{a}/{s}.json")
            if r is not None:
                res[s][a] = (int(k), r)
done = {a: sum(1 for s in res if a in res[s]) for a in agents}
print("flights done:", done)
base = agents[0]
for a in agents[1:]:
    pairs = [(res[s][base], res[s][a]) for s in res if base in res[s] and a in res[s]]
    if not pairs:
        continue
    print(f"== {a} vs {base}: {len(pairs)} paired seeds")
    m_tot, v_tot = 0.0, 0.0
    for k in sorted(CREW):
        sel = [(b, c) for b, c in pairs if b[0] == k]
        if not sel:
            continue
        bm = [sum(mist(b[1])) for b, c in sel]; cm = [sum(mist(c[1])) for b, c in sel]
        bmi = sum(mist(b[1])[0] for b, c in sel); bfa = sum(mist(b[1])[1] for b, c in sel)
        cmi = sum(mist(c[1])[0] for b, c in sel); cfa = sum(mist(c[1])[1] for b, c in sel)
        d = np.array(cm, float) - np.array(bm, float)
        se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0.0
        cov_b = np.mean([b[1]["coverage"] for b, c in sel]); cov_c = np.mean([c[1]["coverage"] for b, c in sel])
        land = sum(1 for b, c in sel if not (c[1].get("landed") and c[1].get("end") == "landed"))
        print(f"   crew {k}: seeds {len(sel):3d} | {base} {bmi:3d} missed + {bfa:2d} FA = {sum(bm):3d} | {a} {cmi:3d} + {cfa:2d} = {sum(cm):3d}"
              f" | diff {d.mean():+.3f} +- {se:.3f}/night | coverage {cov_b:.3f} -> {cov_c:.3f} | not landed {land}")
        m_tot += CREW[k] * d.mean(); v_tot += (CREW[k] * se) ** 2
    print(f"   re-weighted to the crew mix: {400 * m_tot:+.1f} +- {400 * v_tot ** 0.5:.1f} night mistakes per 2000 seeds (z {m_tot / max(1e-9, v_tot ** 0.5):+.2f})")
