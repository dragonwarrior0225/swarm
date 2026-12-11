"""Ship decision summary for a night-only candidate vs v100: python3 c40/decide118.py [CAND_TAG=v118]
Paired night mistakes (missed + FA) on common theft seeds for fresh5, fresh6 and the 1222 set (a100), combined
with se; natural crew-mix mistakes per night theft seed; night empties FA/coverage."""
import json, glob, os, sys, math
tag = sys.argv[1] if len(sys.argv) > 1 else "v118"
C = "/root/swarm_dev/c40/"
CREW = {1: .45, 2: .35, 3: .13, 4: .05, 5: .02}
sets = [("fresh5", "f5_v100", f"f5_{tag}n"), ("fresh6", "f6_v100", f"f6_{tag}"), ("a1222", "a100", f"a{tag[1:]}n")]
def load(d):
    out = {}
    for f in glob.glob(C + d + "/*.json"):
        try: r = json.load(open(f))
        except Exception: continue
        if r["night"] and r["threats"] > 0: out[os.path.basename(f)] = r
    return out
tot = [0, 0, 0.0, 0]
for name, a, b in sets:
    A, B = load(a), load(b); common = sorted(set(A) & set(B))
    if not common: print(name, "no common seeds"); continue
    da = [A[s]["missed"] + A[s]["fa"] for s in common]; db = [B[s]["missed"] + B[s]["fa"] for s in common]
    diff = [y - x for x, y in zip(da, db)]; se = math.sqrt(sum(d * d for d in diff))
    ma = sum(A[s]["missed"] for s in common); fa_a = sum(A[s]["fa"] for s in common)
    mb = sum(B[s]["missed"] for s in common); fa_b = sum(B[s]["fa"] for s in common)
    print(f"{name:7s} {len(common):4d} seeds  v100 {sum(da):3d} (miss {ma} FA {fa_a})  {tag} {sum(db):3d} (miss {mb} FA {fa_b})  diff {sum(diff):+d} se {se:.1f}")
    tot[0] += sum(da); tot[1] += sum(db); tot[2] += se * se; tot[3] += len(common)
print(f"ALL     {tot[3]:4d} seeds  v100 {tot[0]}  {tag} {tot[1]}  diff {tot[1] - tot[0]:+d} se {math.sqrt(tot[2]):.1f}"
      f"  per 100 night theft seeds {100 * (tot[1] - tot[0]) / max(1, tot[3]):+.1f}")
for d in [f"f5e_{tag}n", f"f6e_{tag}", "f6e_v100"]:
    fs = glob.glob(C + d + "/*.json"); rs = [json.load(open(f)) for f in fs]
    cov = [r.get("coverage") for r in rs if r.get("coverage") is not None]
    print(f"empties {d:12s} {len(rs):3d} seeds FA {sum(r['fa'] for r in rs)} coverage {sum(cov) / len(cov) if cov else float('nan'):.4f}")
