"""Stratified paired comparison on NIGHT seeds (queue_x140 order: strata by v100's result on the seed).
  python cmp_strat.py CAND_DIRS [OTHER_DIRS]      (comma-separated dirs under c40/)
Strata: m = theft seed where v100 made a mistake, c = theft seed where v100 was clean, e = empty seed.
Natural mix per 2000 seeds: 400 night theft (m and c in their population shares) + 600 night empties.
Prints per stratum the paired difference to v100, the weighted estimate of the change in mistakes per 2000 seeds with its
standard error (sampling + the uncertainty of the m share), and, with OTHER_DIRS, the same for CAND - OTHER on common seeds.
Seeds in c40/smoke140.txt (used while writing the rules) are left out."""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
def load(dirs):
    out = {}
    for d in dirs.split(","):
        for f in glob.glob(f"c40/{d}/*.json"):
            try: out[os.path.basename(f)[:-5]] = json.load(open(f))
            except Exception: pass
    return out
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"):
        base.setdefault(os.path.basename(f)[:-5], f)
smoke = set(open("c40/smoke140.txt").read().split())
# population: every night seed of queue_x135n.txt with its v100 result
pop = {}
for ln in open("c40/queue_x135n.txt"):
    seed = ln.split()[2]
    b = json.load(open(base[seed]))
    pop[seed] = ("e" if not b["threats"] else "m" if b["missed"] + b["fa"] > 0 else "c", b["missed"] + b["fa"], b)
N = collections.Counter(v[0] for v in pop.values())
p_m = N["m"] / (N["m"] + N["c"])
se_pm = math.sqrt(p_m * (1 - p_m) / (N["m"] + N["c"]))
W = {"m": 400 * p_m, "c": 400 * (1 - p_m), "e": 600.0}
v100_theft = sum(v[1] for v in pop.values() if v[0] != "e") / (N["m"] + N["c"])
v100_empty = sum(v[1] for v in pop.values() if v[0] == "e") / max(1, N["e"])
v100_night = 400 * v100_theft + 600 * v100_empty
DAY = 400 * 0.121                      # v100 day theft mistakes per 2000 seeds (day empties: 0), unchanged by the night arms
def mist(r): return r["missed"] + r["fa"]
def table(name, cand, ref=None):
    """ref None: against v100 (population baseline); else against another candidate on common seeds."""
    est, var, lines, stat = 0.0, 0.0, [], {}
    for k in "mce":
        seeds = [s for s in cand if s in pop and pop[s][0] == k and s not in smoke and (ref is None or s in ref)]
        n = len(seeds)
        if not n:
            lines.append(f"   {k}: no seeds"); stat[k] = None; continue
        a = [mist(ref[s]) if ref is not None else pop[s][1] for s in seeds]
        c = [mist(cand[s]) for s in seeds]
        d = [y - x for x, y in zip(a, c)]
        mean = sum(d) / n
        v = sum((x - mean) ** 2 for x in d) / max(1, n - 1)
        if k == "e" and v == 0.0:            # no false alarm seen on empties: allow for up to ~1 unseen FA seed in n
            v = (1.0 / n) * (1 - 1.0 / n)
        est += W[k] * mean; var += W[k] ** 2 * v / n; stat[k] = mean
        cm, cf = sum(cand[s]["missed"] for s in seeds), sum(cand[s]["fa"] for s in seeds)
        lines.append(f"   {k}: n {n:4d} | ref {sum(a):4d} ({sum(a) / n:.3f}) | cand missed {cm:3d} fa {cf:3d} = {cm + cf:4d} ({(cm + cf) / n:.3f})"
                     f" | diff {sum(d):+4d} | better {sum(x < 0 for x in d):3d} worse {sum(x > 0 for x in d):3d} | weight {W[k]:.0f}")
    if stat.get("m") is not None and stat.get("c") is not None:
        var += (400 * (stat["m"] - stat["c"]) * se_pm) ** 2
    se = math.sqrt(var)
    print(name); print("\n".join(lines))
    print(f"   => change per 2000 seeds: {est:+.1f} +- {se:.1f} mistakes  (z {est / max(se, 1e-9):+.2f})   x5 change {-0.0025 * est:+.3f} +- {0.0025 * se:.3f}")
    return est, se
cand = load(sys.argv[1])
print(f"population (night): {dict(N)}  m share {p_m:.3f}  v100 night theft {v100_theft:.3f}/seed, night empties {v100_empty:.4f}/seed"
      f"  -> v100 total about {v100_night + DAY:.0f} mistakes per 2000, x5 about {0.978 - 0.0025 * (v100_night + DAY):.3f}")
est, se = table(f"{sys.argv[1]} against v100", cand)
tot = v100_night + DAY + est
print(f"   candidate total about {tot:.0f} mistakes per 2000 -> x5 about {0.978 - 0.0025 * tot:.3f} (+- {0.0025 * se:.3f}; day part taken as v100's)")
use = [s for s in cand if s in pop and s not in smoke]
print(f"   agent exceptions {sum(bool(cand[s].get('errors')) for s in use)}  not landed {sum(not cand[s].get('landed') for s in use)}"
      f"  coverage diff {sum(cand[s]['coverage'] - pop[s][2]['coverage'] for s in use) / max(1, len(use)):+.4f}"
      f"  seed score diff on seeds clean for both {(lambda z: sum(z) / max(1, len(z)))([cand[s].get('score', 0) - pop[s][2].get('score', 0) for s in use if mist(cand[s]) == 0 and pop[s][1] == 0]):+.4f}")
if len(sys.argv) > 2:
    other = load(sys.argv[2])
    e2, s2 = table(f"{sys.argv[2]} against v100", other)
    table(f"{sys.argv[1]} minus {sys.argv[2]} on common seeds", cand, other)
