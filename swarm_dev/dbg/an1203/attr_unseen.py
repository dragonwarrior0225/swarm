"""Weighted attribution of a night candidate's reports on seeds that were NOT used during the v130-v141 development
(i.e. not among the lines v133 started), strata by v100's result, per 2000 natural-mix seeds (m 80.2, c 319.8 night theft).
  python attr_unseen.py CAND_DIRS [RESTRICT_DIRS] [all|dev|new]
RESTRICT_DIRS: only seeds that also have a log there (same sample for two candidates).  Default part: new."""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
cands = sys.argv[1].split(",")
restrict = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] not in ("", "-") else None
part = sys.argv[3] if len(sys.argv) > 3 else "new"
LUX_MIN, LUX_MAX = float(os.environ.get("LUX_MIN", 0)), float(os.environ.get("LUX_MAX", 9))   # moon-light class filter
lux = json.load(open("c40/moon_lux.json"))
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f)[:-5], f)
started133 = set()
for ln in open("c40/qtimes.log"):
    w = ln.split()
    if len(w) >= 6 and w[0] == "start" and w[3] == "v133/drone_agent.py": started133.add(w[5])
pop = {ln.split()[2] for ln in open("c40/queue_x135n.txt")}
ok = None
if restrict:
    ok = set()
    for d in restrict: ok |= {os.path.basename(f)[:-5] for f in glob.glob(f"c40/{d}/*.json")}
logs = {}
for d in cands:
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)[:-5]
        if s not in pop or s not in base or (ok is not None and s not in ok): continue
        if not (LUX_MIN <= lux.get(s, [1.0])[0] < LUX_MAX): continue
        if part == "new" and s in started133: continue
        if part == "dev" and s not in started133: continue
        try: logs[s] = json.load(open(f))
        except Exception: pass
B = {s: json.load(open(base[s])) for s in logs}
strat = {s: ("e" if not B[s]["threats"] else "m" if B[s]["missed"] + B[s]["fa"] > 0 else "c") for s in logs}
n = collections.Counter(strat.values())
allB = {s2: json.load(open(base[s2])) for s2 in pop if s2 in base and LUX_MIN <= lux.get(s2, [1.0])[0] < LUX_MAX}
th = [s2 for s2 in allB if allB[s2]["threats"]]
n_all_theft = sum(1 for s2 in pop if s2 in base and json.load(open(base[s2]))["threats"]) if (LUX_MIN > 0 or LUX_MAX < 9) else len(th)
pm = sum(allB[s2]["missed"] + allB[s2]["fa"] > 0 for s2 in th) / max(1, len(th))
cls_seeds = 400.0 * len(th) / max(1, n_all_theft)          # this class's night theft seeds per 2000 natural seeds
W = {"m": cls_seeds * pm / max(1, n["m"]), "c": cls_seeds * (1 - pm) / max(1, n["c"]), "e": 600.0 / max(1, n["e"])}
T = collections.Counter(); raw = collections.Counter()
def add(key, s, v=1):
    T[key] += W[strat[s]] * v; raw[key] += v
for s, r in logs.items():
    if strat[s] == "e":
        add(("FA on empties",), s, r["fa"]); continue
    add(("v100", "missed"), s, B[s]["missed"]); add(("v100", "fa"), s, B[s]["fa"])
    add(("cand", "missed"), s, r["missed"]); add(("cand", "fa"), s, r["fa"])
    add(("cand", "reports"), s, len(r["verdicts"])); add(("v100", "reports"), s, len(B[s]["verdicts"]))
    for v in B[s]["verdicts"]:
        if v != "valid": add(("v100 FA", v), s)
    rp, tr = r.get("rep_paths") or [], r["truth_reports"]
    if len(rp) != len(tr):
        for q in tr:
            if q["verdict"] != "valid": add(("cand FA", q["verdict"], "?"), s)
        continue
    paths, prev = [], None
    for (kind, zi, why, extra), q in zip(rp, tr):
        p = "thermal" if kind == "thermal" else ("extra" if zi == prev else "middle")
        prev = zi if kind != "thermal" else None
        paths.append(p)
    first = {}
    for i, q in enumerate(tr):
        th = q["who"]["thief"] if q.get("who") else None
        add(("cand reports by path", paths[i], q["verdict"]), s)
        if q["verdict"] == "valid": first.setdefault(th, i)
        elif q["verdict"] == "repeat":
            j = first.get(th)
            add(("cand repeat", "repeat by " + paths[i] + " [" + str(rp[i][2]) + "]", "first by " + (paths[j] if j is not None else "?")), s)
            add(("cand repeat, first report by", paths[j] if j is not None else "?"), s)
        else:
            add(("cand FA", q["verdict"], paths[i]), s)
print(f"part: {part}   seeds {dict(n)}   (weights per seed: m {W['m']:.3f}, c {W['c']:.3f})")
for who in ("v100", "cand"):
    print(f"  {who:5s} per 2000 seeds: missed {T[(who, 'missed')]:6.1f}  FA {T[(who, 'fa')]:6.1f}  total {T[(who, 'missed')] + T[(who, 'fa')]:6.1f}   reports {T[(who, 'reports')]:6.1f}"
          f"   (raw missed {raw[(who, 'missed')]}, fa {raw[(who, 'fa')]})")
for head in ("v100 FA", "cand FA", "cand repeat, first report by", "cand repeat", "cand reports by path"):
    print(head + ":")
    for k, v in sorted(((k, v) for k, v in T.items() if k[0] == head), key=lambda z: -z[1]):
        print(f"    {v:6.1f} per 2000 (raw {raw[k]:3d})  {' | '.join(k[1:])}")
if n["e"]: print("FA on empties (raw):", raw[("FA on empties",)], "in", n["e"])
