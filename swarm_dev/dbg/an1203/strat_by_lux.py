"""Stratified paired comparison against v100 by moon-light class (night theft seeds), per part of the queue.
  python strat_by_lux.py CAND_DIRS [new|dev|all] [EDGES like 0.0111,0.0226]
Inside each lux class: strata m (v100 mistake seed) / c (v100 clean seed) weighted by that class's own population shares;
prints per class the estimated change in mistakes per night theft seed and the class's contribution per 2000 natural seeds."""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
lux = json.load(open("c40/moon_lux.json"))
cand_dirs = sys.argv[1]; part = sys.argv[2] if len(sys.argv) > 2 else "new"
edges = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.0111, 0.0226]
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f)[:-5], f)
started133 = set()
for ln in open("c40/qtimes.log"):
    w = ln.split()
    if len(w) >= 6 and w[0] == "start" and w[3] == "v133/drone_agent.py": started133.add(w[5])
pop = [ln.split()[2] for ln in open("c40/queue_x135n.txt")]
B = {s: json.load(open(base[s])) for s in pop if s in base}
theft = [s for s in pop if s in B and B[s]["threats"]]
def cls(s):
    v = lux[s][0]
    return sum(v >= e for e in edges)
R = {}
for d in cand_dirs.split(","):
    for f in glob.glob(f"c40/{d}/*.json"):
        try: R[os.path.basename(f)[:-5]] = json.load(open(f))
        except Exception: pass
names = [f"lux < {edges[0]}"] + [f"{edges[i]} - {edges[i+1]}" for i in range(len(edges) - 1)] + [f"lux >= {edges[-1]}"]
def mist(r): return r["missed"] + r["fa"]
tot_est, tot_var = 0.0, 0.0
print(f"candidate {cand_dirs}   part: {part}")
for c in range(len(edges) + 1):
    P = [s for s in theft if cls(s) == c]
    nm = sum(mist(B[s]) > 0 for s in P); pm = nm / len(P)
    share = len(P) / len(theft)
    use = [s for s in P if s in R and (part == "all" or (part == "new") == (s not in started133))]
    out = []; est = 0.0; var = 0.0; ok = True
    for k, w in (("m", pm), ("c", 1 - pm)):
        S = [s for s in use if (mist(B[s]) > 0) == (k == "m")]
        if len(S) < 2: ok = False; out.append(f"{k}: n {len(S)}"); continue
        d = [mist(R[s]) - mist(B[s]) for s in S]; mean = sum(d) / len(S)
        v = sum((x - mean) ** 2 for x in d) / (len(S) - 1)
        est += w * mean; var += w * w * v / len(S)
        out.append(f"{k}: n {len(S):3d} v100 {sum(mist(B[s]) for s in S):3d} -> {sum(mist(R[s]) for s in S):3d} (missed {sum(B[s]['missed'] for s in S):3d}->{sum(R[s]['missed'] for s in S):3d}, FA {sum(B[s]['fa'] for s in S):3d}->{sum(R[s]['fa'] for s in S):3d})")
    v100_rate = sum(mist(B[s]) for s in P) / len(P)
    line = f"  {names[c]:18s} pop {len(P):4d} (v100 {v100_rate:.3f}/seed, m share {pm:.2f}) | " + " | ".join(out)
    if ok:
        se = math.sqrt(var)
        line += f" || change {est:+.3f} +- {se:.3f} /seed = {400 * share * est:+6.1f} +- {400 * share * se:4.1f} per 2000"
        tot_est += 400 * share * est; tot_var += (400 * share * se) ** 2
    print(line)
print(f"  sum over classes: {tot_est:+.1f} +- {math.sqrt(tot_var):.1f} per 2000 seeds")
