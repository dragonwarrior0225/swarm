"""Paired comparison of probe runs on the same seeds: per man, was he shown well (narrow >= 6 px, box >= 14 px, >= 2
inside frames) BEFORE he first heard the drone (A), only after (B), or never (C).  Dev tool.
  python viz/probe_pair.py DIR_BASE DIR_CAND [DIR_CAND ...]"""
import json, glob, os, sys, math, collections
def load(d):
    out = {}
    for f in glob.glob(f"/root/swarm_dev/{d}/*.json"):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if "rows" not in r:
            continue
        men = []
        for n, rows in enumerate(r["rows"]):
            ins = [x for x in rows if x[10]]
            if not ins:
                continue
            good = [x for x in ins if x[2] and x[3] >= 6 and x[5] >= 14]
            heard = [x for x in ins if x[7]]
            t_h = heard[0][0] if heard else None
            before = [x for x in good if t_h is None or x[0] < t_h]
            cls = "A" if len(before) >= 2 else "B" if len(good) >= 2 else "C"
            men.append((n, cls, r["men"][n]["reaction"]))
        out[os.path.basename(f)] = dict(night=r["night"], men=men, cov=r["coverage"], t_home=r["t_home"], end=r["end"], landed=r["landed"])
    return out
dirs = sys.argv[1:]; R = [load(d) for d in dirs]
common = set.intersection(*(set(r) for r in R))
print(f"common seeds {len(common)}")
for night in (False, True):
    S = sorted(s for s in common if R[0][s]["night"] == night)
    print(f"\n{'NIGHT' if night else 'DAY'}: {len(S)} seeds, {sum(len(R[0][s]['men']) for s in S)} men inside")
    for d, RR in zip(dirs, R):
        c = collections.Counter(m[1] for s in S for m in RR[s]["men"]); n = sum(c.values()) or 1
        cov = sum(RR[s]["cov"] for s in S) / max(1, len(S)); th = sorted(RR[s]["t_home"] or 0 for s in S)
        print(f"  {d:22s} seen before hearing {c['A']:4d} ({100*c['A']/n:4.1f}%) | only after {c['B']:3d} ({100*c['B']/n:4.1f}%) | never {c['C']:3d} ({100*c['C']/n:4.1f}%)"
              f" | coverage {cov:.3f} | home at median {th[len(th)//2] if th else 0:.0f} s | landed {sum(RR[s]['landed'] for s in S)}/{len(S)}")
    for d, RR in zip(dirs[1:], R[1:]):
        diffs = []
        for s in S:
            a = {m[0]: m[1] == "A" for m in R[0][s]["men"]}; b = {m[0]: m[1] == "A" for m in RR[s]["men"]}
            diffs.append(sum(b.get(k, False) for k in set(a) | set(b)) - sum(a.get(k, False) for k in set(a) | set(b)))
        if diffs:
            m = sum(diffs) / len(diffs); sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / max(1, len(diffs) - 1)); se = sd / math.sqrt(len(diffs))
            print(f"  {d} vs {dirs[0]}: men seen-before-hearing per seed {m:+.3f} +- {se:.3f} (z {m / se if se else 0:+.1f}); total {sum(diffs):+d}")
