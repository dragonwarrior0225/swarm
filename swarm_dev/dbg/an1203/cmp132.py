"""Paired comparison of a candidate (collect132 logs) against v100 on the same seeds.
  python cmp132.py CAND_DIR[,CAND_DIR...] [BASE_DIRS]
Categories: night/day x theft (lone, crew) / empty.  Mistakes = missed + false alarms.  Also the candidate's verdicts by
report path (thermal frame / extra box of a close-up / the close-up's middle man), agent exceptions, coverage."""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
cands = sys.argv[1].split(",")
bases = (sys.argv[2] if len(sys.argv) > 2 else "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100").split(",")
base = {}
for b in bases:
    for f in glob.glob(f"c40/{b}/*.json"):
        base.setdefault(os.path.basename(f), f)
rows = collections.defaultdict(list)
paths = {True: collections.Counter(), False: collections.Counter()}
errs, cov, notland, nb = 0, [], 0, 0
slow = []
for d in cands:
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        try: r = json.load(open(f))
        except Exception: continue
        if s not in base: nb += 1; continue
        b = json.load(open(base[s]))
        cat = ("night" if r["night"] else "day", "empty" if not r["threats"] else "lone" if r["threats"] == 1 else "crew")
        rows[cat].append((b["missed"], b["fa"], r["missed"], r["fa"], r["seed"], b["coverage"], r["coverage"], b.get("score", 0.0), r.get("score", 0.0)))
        if r.get("errors"): errs += 1
        if not r.get("landed"): notland += 1
        rp = r.get("rep_paths")
        tr = r["truth_reports"]
        if rp is not None and len(rp) == len(tr):
            prev = None
            for (kind, zi, why, extra), q in zip(rp, tr):
                path = "thermal" if kind == "thermal" else ("extra" if zi == prev else "middle")
                prev = zi if kind != "thermal" else None
                paths[r["night"]][(path, q["verdict"])] += 1
        elif rp is not None:
            paths[r["night"]][("?? count mismatch", len(rp) - len(tr))] += 1
def line(name, rs):
    n = len(rs)
    if not n: return
    bm, bf, cm, cf = (sum(x[i] for x in rs) for i in range(4))
    diffs = [(x[2] + x[3]) - (x[0] + x[1]) for x in rs]
    mean = sum(diffs) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in diffs) / max(1, n - 1))
    se = sd * math.sqrt(n)
    covd = sum(x[6] - x[5] for x in rs) / n
    print(f"{name:22s} n {n:5d} | v100 missed {bm:4d} fa {bf:4d} = {bm + bf:4d} ({(bm + bf) / n:.3f}/seed) | cand missed {cm:4d} fa {cf:4d} = {cm + cf:4d} ({(cm + cf) / n:.3f}/seed)"
          f" | diff {sum(diffs):+5d} +- {se:4.1f} | better {sum(v < 0 for v in diffs)} worse {sum(v > 0 for v in diffs)} | cov {covd:+.4f}")
    return n, (bm + bf) / n, (cm + cf) / n
res = {}
for when in ("night", "day"):
    for kind in ("lone", "crew", "empty"):
        res[(when, kind)] = line(f"{when} {kind}", rows[(when, kind)])
    res[(when, "theft")] = line(f"{when} THEFT", rows[(when, "lone")] + rows[(when, "crew")])
line("ALL night", rows[("night", "lone")] + rows[("night", "crew")] + rows[("night", "empty")])
line("ALL day", rows[("day", "lone")] + rows[("day", "crew")] + rows[("day", "empty")])
# natural mix: 2000 seeds = 800 theft (half night) + 1200 empty (half night)
def mix(i):
    tot, ok = 0.0, True
    for when in ("night", "day"):
        t, e = res.get((when, "theft")), res.get((when, "empty"))
        if t is None: ok = False; continue
        tot += 400 * t[i] + (600 * e[i] if e is not None else 0.0)
    return tot, ok
(mb, ok), (mc, _) = mix(1), mix(2)
print(f"natural mix, mistakes per 2000 seeds (empties counted where run): v100 {mb:.0f}  cand {mc:.0f}  -> x5 about {0.978 - 0.0025 * mb:.3f} -> {0.978 - 0.0025 * mc:.3f}" + ("" if ok else "   (one of day/night missing: partial)"))
print("no baseline:", nb, " seeds with agent exceptions:", errs, " not landed:", notland)
for n in (True, False):
    c = paths[n]
    if not c: continue
    print("NIGHT" if n else "DAY", "candidate verdicts by report path:")
    for path in ("middle", "extra", "thermal"):
        v = {k[1]: c[k] for k in c if k[0] == path}
        tot = sum(v.values())
        if tot: print(f"   {path:8s} {tot:5d}  valid {v.get('valid', 0):5d}  " + "  ".join(f"{k} {v[k]}" for k in sorted(v) if k != "valid"))
    for k in c:
        if k[0].startswith("??"): print("   ", k, c[k])
