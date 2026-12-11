"""Paired day comparison on a dev plan: python3 dbg/an1209d/cmp_day.py PLAN_JSON CAND_DIR [BASE_DIR]
Baseline = BASE_DIR's flights if given, else the plan's logged `base` results. Re-weighted to the crew mix, per 2000 seeds
(400 day theft seeds)."""
import json, sys, glob, os, math, collections
plan = json.load(open(sys.argv[1])); cand_dir = sys.argv[2]; base_dir = sys.argv[3] if len(sys.argv) > 3 else None
W = {int(k): v for k, v in plan["weights_crew"].items()}


def load(d):
    out = {}
    for f in glob.glob(os.path.join(d, "*.json")):
        try:
            j = json.load(open(f))
        except Exception:
            continue
        out[str(j["seed"])] = j
    return out


cand = load(cand_dir)
base = load(base_dir) if base_dir else plan["base"]
rows = collections.defaultdict(list); ver = [collections.Counter(), collections.Counter()]
cov = [[], []]; notland = 0; n = 0
for s in plan["seeds"]:
    s = str(s)
    if s not in cand or s not in base:
        continue
    b, c = base[s], cand[s]
    if c["threats"] != b["threats"]:
        print("threat mismatch", s); continue
    n += 1
    rows[c["threats"]].append((b["missed"], b["fa"], c["missed"], c["fa"]))
    cov[0].append(b["coverage"]); cov[1].append(c["coverage"])
    notland += 0 if c.get("landed", c.get("end") == "landed") else 1
    for v in c.get("verdicts", []):
        ver[1][v] += 1
    for v in (b.get("verdicts") or []):
        ver[0][v] += 1
print(f"== {cand_dir} vs {'logged base' if not base_dir else base_dir}: {n} paired day theft seeds")
tot = var = tb = tc = 0.0
for k in sorted(rows):
    r = rows[k]; m = len(r)
    d = [(x[2] + x[3]) - (x[0] + x[1]) for x in r]
    mean = sum(d) / m; sd = (sum((x - mean) ** 2 for x in d) / max(1, m - 1)) ** 0.5; se = sd / m ** 0.5
    bm, bf, cm, cf = (sum(x[i] for x in r) for i in range(4))
    print(f"   crew {k}: seeds {m:4d} | base {bm:3d} missed + {bf:3d} FA = {bm + bf:3d} | cand {cm:3d} + {cf:3d} = {cm + cf:3d} | diff {mean:+.3f} +- {se:.3f}/seed")
    tot += W[k] * mean; var += (W[k] * se) ** 2; tb += W[k] * (bm + bf) / m; tc += W[k] * (cm + cf) / m
print(f"   re-weighted per 2000 seeds: base {400 * tb:.1f} -> cand {400 * tc:.1f} | diff {400 * tot:+.1f} +- {400 * var ** 0.5:.1f} (z {tot / max(1e-9, var ** 0.5):+.2f})")
print(f"   coverage {sum(cov[0]) / max(1, n):.4f} -> {sum(cov[1]) / max(1, n):.4f} | not landed {notland} | cand verdicts {dict(ver[1])}" + (f" | base verdicts {dict(ver[0])}" if ver[0] else ""))
