"""Leaderboard-style score (x5 rule: mean seed score - 5 x mistakes per seed) for v100 and a candidate whose day
behaviour equals v100's, with the stratified night sample weighted back to the natural mix.
  python final_strat.py NIGHT_CAND_DIRS
Mix: 40% theft seeds (half night), 60% empty seeds (half night).  Day: all v100 day runs (both agents).  Night theft:
strata by v100's result (mistake / clean) at their population shares.  Night empties: the candidate's finished ones."""
import json, glob, os, sys, math
os.chdir("/root/swarm_dev")
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f)[:-5], json.load(open(f)))
cand = {}
for d in sys.argv[1].split(","):
    for f in glob.glob(f"c40/{d}/*.json"):
        try: cand[os.path.basename(f)[:-5]] = json.load(open(f))
        except Exception: pass
smoke = set(open("c40/smoke140.txt").read().split())
pop = [ln.split()[2] for ln in open("c40/queue_x140a.txt")]
def mist(r): return r["missed"] + r["fa"]
strata = {"m": [s for s in pop if base[s]["threats"] and mist(base[s]) > 0], "c": [s for s in pop if base[s]["threats"] and mist(base[s]) == 0],
          "e": [s for s in pop if not base[s]["threats"]]}
p_m = len(strata["m"]) / (len(strata["m"]) + len(strata["c"]))
day_t = [r for r in base.values() if not r["night"] and r["threats"]]
day_e = [r for r in base.values() if not r["night"] and not r["threats"]]
def mean(v): return sum(v) / max(1, len(v))
out = {}
for name in ("v100", "cand"):
    get = (lambda s: base[s]) if name == "v100" else (lambda s: cand[s])
    done = {k: [s for s in v if s in cand and s not in smoke] for k, v in strata.items()}
    nt_score = p_m * mean([get(s)["score"] for s in done["m"]]) + (1 - p_m) * mean([get(s)["score"] for s in done["c"]])
    nt_mis = p_m * mean([mist(get(s)) for s in done["m"]]) + (1 - p_m) * mean([mist(get(s)) for s in done["c"]])
    ne_score = mean([get(s)["score"] for s in done["e"]]); ne_mis = mean([mist(get(s)) for s in done["e"]])
    dt_score = mean([r["score"] for r in day_t]); dt_mis = mean([mist(r) for r in day_t])
    de_score = mean([r["score"] for r in day_e]); de_mis = mean([mist(r) for r in day_e])
    score = 0.4 * 0.5 * (nt_score + dt_score) + 0.6 * 0.5 * (ne_score + de_score)
    mis = 0.4 * 0.5 * (nt_mis + dt_mis) + 0.6 * 0.5 * (ne_mis + de_mis)
    out[name] = (score, mis)
    print(f"{name:5s}: night theft {nt_mis:.3f} mistakes/seed (score {nt_score:.4f}) | day theft {dt_mis:.3f} ({dt_score:.4f}) | night empties {ne_mis:.4f} | day empties {de_mis:.4f}"
          f" | plain mean {score:.4f} | mistakes per 2000 seeds {2000 * mis:.0f} | x5 {score - 5 * mis:.3f}")
print(f"seeds used: night theft m {len(done['m'])} c {len(done['c'])}, night empties {len(done['e'])}, day theft {len(day_t)}, day empties {len(day_e)};  x5 change {out['cand'][0] - 5 * out['cand'][1] - out['v100'][0] + 5 * out['v100'][1]:+.3f}")
