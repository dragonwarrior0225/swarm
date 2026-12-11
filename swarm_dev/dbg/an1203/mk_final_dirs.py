"""Natural-mix result dirs (symlinks) for c40/final_score.py from the stratified night runs of a candidate whose day
behaviour equals v100's (checked by day_regress.py).
  python mk_final_dirs.py TAG NIGHT_CAND_DIRS
Night theft: every finished v100-clean seed + the first round(n_clean * m/c population ratio) v100-mistake seeds (queue
order, so not chosen by the candidate's result); day theft: as many v100 day seeds (random, fixed rng), used for both
runs; empties: the candidate's finished night empties + as many v100 day empties.
Writes c40/fin_TAG_{cand,v100}_{theft,empty}."""
import json, glob, os, sys, random
os.chdir("/root/swarm_dev")
tag, cdirs = sys.argv[1], sys.argv[2].split(",")
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f)[:-5], os.path.abspath(f))
cand = {}
for d in cdirs:
    for f in glob.glob(f"c40/{d}/*.json"): cand[os.path.basename(f)[:-5]] = os.path.abspath(f)
smoke = set(open("c40/smoke140.txt").read().split())
order = [ln.split()[2] for ln in open("c40/queue_x140a.txt")]
pop = {s: json.load(open(base[s])) for s in order}
N = {"m": sum(1 for r in pop.values() if r["threats"] and r["missed"] + r["fa"] > 0), "c": sum(1 for r in pop.values() if r["threats"] and r["missed"] + r["fa"] == 0)}
done = [s for s in order if s in cand and s not in smoke]
cl = [s for s in done if pop[s]["threats"] and pop[s]["missed"] + pop[s]["fa"] == 0]
mi = [s for s in done if pop[s]["threats"] and pop[s]["missed"] + pop[s]["fa"] > 0]
em = [s for s in done if not pop[s]["threats"]]
n_m = min(len(mi), round(len(cl) * N["m"] / N["c"]))
if n_m < round(len(cl) * N["m"] / N["c"]):
    cl = cl[:round(n_m * N["c"] / N["m"])]
night = cl + mi[:n_m]
rng = random.Random(141)
day_t = sorted(s for s, f in base.items() if (lambda r: not r["night"] and r["threats"])(json.load(open(f))))
day_e = sorted(s for s, f in base.items() if (lambda r: not r["night"] and not r["threats"])(json.load(open(f))))
day_t = rng.sample(day_t, min(len(day_t), len(night)))
day_e = rng.sample(day_e, min(len(day_e), len(em)))
def link(d, pairs):
    os.makedirs(d, exist_ok=False)
    for s, f in pairs: os.symlink(f, f"{d}/{s}.json")
link(f"c40/fin_{tag}_cand_theft", [(s, cand[s]) for s in night] + [(s, base[s]) for s in day_t])
link(f"c40/fin_{tag}_v100_theft", [(s, base[s]) for s in night] + [(s, base[s]) for s in day_t])
link(f"c40/fin_{tag}_cand_empty", [(s, cand[s]) for s in em] + [(s, base[s]) for s in day_e])
link(f"c40/fin_{tag}_v100_empty", [(s, base[s]) for s in em] + [(s, base[s]) for s in day_e])
print(f"night theft {len(night)} (clean {len(cl)} + mistake {n_m}; population ratio {N['m']}/{N['c']}), day theft {len(day_t)}, night empties {len(em)}, day empties {len(day_e)}")
