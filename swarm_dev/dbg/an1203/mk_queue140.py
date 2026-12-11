"""Night queue for the two final arms (v140 = arm A, v139 = arm B), same seeds for both, in a stratified order:
strata by v100's result on the seed (theft with a mistake / theft clean / empty), cycle of 8 = 3 + 3 + 2, the seeds v133
finished first inside each stratum, then queue_x135n order.  Known problem seeds (used while writing the rules) go first
and are listed in c40/smoke140.txt so the estimate can leave them out.
  python mk_queue140.py > c40/queue_x140.txt"""
import json, glob, os, sys
os.chdir("/root/swarm_dev")
SMOKE = ["24247504", "33111972", "44058709", "31434201", "10054149", "22724008", "21615673"]
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"):
        base.setdefault(os.path.basename(f)[:-5], f)
done133 = set()
for d in "a133n f5_v133n f6_v133n f5e_v133n f6e_v133n".split():
    done133 |= {os.path.basename(f)[:-5] for f in glob.glob(f"c40/{d}/*.json")}
strata = {"m": [], "c": [], "e": []}
smoke, nobase = [], 0
for ln in open("c40/queue_x135n.txt"):
    agent, out, seed, col = ln.split()
    if seed not in base:
        nobase += 1
        continue
    b = json.load(open(base[seed]))
    row = (out, seed)
    if any(seed.startswith(s) for s in SMOKE):
        smoke.append(row); continue
    k = "e" if not b["threats"] else ("m" if b["missed"] + b["fa"] > 0 else "c")
    strata[k].append(row)
for k in strata:
    strata[k].sort(key=lambda r: r[1] not in done133)          # stable: v133-finished seeds first
order = list(smoke)
pos = {k: 0 for k in strata}
cycle = "mcmcemce"
while any(pos[k] < len(strata[k]) for k in strata):
    for k in cycle:
        if pos[k] < len(strata[k]):
            order.append(strata[k][pos[k]]); pos[k] += 1
with open("c40/smoke140.txt", "w") as fh:
    fh.write("\n".join(s for _, s in smoke) + "\n")
for out, seed in order:
    for v in ("140", "139"):
        print(f"v{v}/drone_agent.py {out.replace('135n', v + 'n')} {seed} collect132.py")
sys.stderr.write(f"strata {dict((k, len(v)) for k, v in strata.items())} smoke {len(smoke)} no baseline {nobase} "
                 f"v133-finished in strata {dict((k, sum(r[1] in done133 for r in v)) for k, v in strata.items())}\n")
