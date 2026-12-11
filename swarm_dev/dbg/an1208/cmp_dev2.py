"""Dev read-out on the seeds of c40/dev_crew1208.json: every arm paired against the base arm, by crew size and by crew
style, re-weighted to theft.py CREW; also each arm's own level per 2000.
  python3 dbg/an1208/cmp_dev2.py BASE_DIR ARM_DIR [ARM_DIR ...]      e.g. c40/dcrew_v228 c40/dcrew_v231 c40/dside_v235"""
import json, os, sys, csv, collections
import numpy as np
os.chdir("/root/swarm_dev")
CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
base, arms = sys.argv[1], sys.argv[2:]
plan = json.load(open("c40/dev_crew1208.json"))
style = {}
for _f in ("seedpool/new8000.tsv", "seedpool/new3000.tsv", "seedpool/gen1208/seeds20k.tsv"):
    style.update({row["seed"]: row["style"] for row in csv.DictReader(open(_f), delimiter="\t")})


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid), sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


seeds = [(int(k), s) for k, v in plan["seeds"].items() for s in v]
B = {s: load(f"{base}/{s}.json") for _k, s in seeds}


def level(rows):
    """re-weighted mistakes per 2000 from (crew, mistakes) rows"""
    tot, var = 0.0, 0.0
    for k in CREW:
        x = np.array([m for kk, m in rows if kk == k], float)
        if len(x):
            tot += CREW[k] * x.mean(); var += (CREW[k] * (x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else 0.0)) ** 2
    return 400 * tot, 400 * var ** 0.5


for a in arms:
    C = {s: load(f"{a}/{s}.json") for _k, s in seeds}
    pairs = [(k, s) for k, s in seeds if B[s] is not None and C[s] is not None]
    print(f"== {a} vs {base}: {len(pairs)} paired seeds (of {len(seeds)})")
    m_tot = v_tot = 0.0
    for k in sorted(CREW):
        sel = [s for kk, s in pairs if kk == k]
        if not sel:
            continue
        d = np.array([sum(mist(C[s])) - sum(mist(B[s])) for s in sel], float)
        se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0.0
        bm = sum(mist(B[s])[0] for s in sel); bf = sum(mist(B[s])[1] for s in sel)
        cm = sum(mist(C[s])[0] for s in sel); cf = sum(mist(C[s])[1] for s in sel)
        print(f"   crew {k}: {len(sel):3d} | base {bm:3d}+{bf:2d} | arm {cm:3d}+{cf:2d} | diff {d.mean():+.3f} +- {se:.3f}/night"
              f" | coverage {np.mean([B[s]['coverage'] for s in sel]):.3f} -> {np.mean([C[s]['coverage'] for s in sel]):.3f}"
              f" | not landed {sum(1 for s in sel if C[s].get('end') != 'landed')}")
        m_tot += CREW[k] * d.mean(); v_tot += (CREW[k] * se) ** 2
    lb = level([(k, sum(mist(B[s]))) for k, s in pairs]); lc = level([(k, sum(mist(C[s]))) for k, s in pairs])
    print(f"   RE-WEIGHTED diff {400 * m_tot:+.1f} +- {400 * v_tot ** 0.5:.1f} per 2000 (z {m_tot / max(1e-9, v_tot ** 0.5):+.2f}) | level base {lb[0]:.1f} +- {lb[1]:.1f}, arm {lc[0]:.1f} +- {lc[1]:.1f}")
    for st in ("tight", "loose", "split"):
        sel = [s for k, s in pairs if k >= 2 and style.get(s) == st]
        if sel:
            print(f"   style {st:5s} (crews 2+): {len(sel):3d} nights | base {sum(sum(mist(B[s])) for s in sel):3d} -> arm {sum(sum(mist(C[s])) for s in sel):3d}")
