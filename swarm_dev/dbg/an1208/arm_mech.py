"""Mechanism read-out per arm of a screen (real flights): mistakes by crew, FA kinds, how much of the time after a man
came in he was in the thermal picture (lighthouse stage, until his report), coverage, crew-watch events.
  python3 dbg/an1208/arm_mech.py DIR [DIR ...] [--common]     (--common: only seeds flown by every arm)"""
import json, os, sys, glob, collections
import numpy as np
os.chdir("/root/swarm_dev")
dirs = [a for a in sys.argv[1:] if not a.startswith("--")]
common = "--common" in sys.argv
sets = {d: {os.path.basename(f)[:-5] for f in glob.glob(f"{d}/*.json")} for d in dirs}
keep = set.intersection(*sets.values()) if common else None
for d in dirs:
    seeds = sorted(keep if common else sets[d])
    by = collections.defaultdict(lambda: [0, 0, 0])
    fa_kind = collections.Counter(); ev = collections.Counter(); cov = []
    vis = {True: [0, 0], False: [0, 0]}
    for s in seeds:
        try:
            r = json.load(open(f"{d}/{s}.json"))
        except Exception:  # noqa: BLE001
            continue
        if "truth_reports" not in r:
            continue
        n = int(r["threats"])
        valid = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        fa = [q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid"]
        by[n][0] += 1; by[n][1] += n - len(valid); by[n][2] += len(fa)
        fa_kind.update(fa)
        cov.append(float(r["coverage"]))
        for e in r.get("nlog") or []:
            if isinstance(e, dict) and str(e.get("what", "")).startswith("crew"):
                ev[e["what"]] += 1
        if n < 2:
            continue
        st = {round(fr["t"], 2): fr["stage"] for fr in r["nframes"]}
        inside = {}
        for row in r["timeline"]:
            for k, m in enumerate(row[2:]):
                if m is not None and m[3] and k not in inside:
                    inside[k] = row[0]
        for k in range(n):
            if k not in inside:
                continue
            tot = v = 0
            for fr in r["tframes"]:
                t = fr["t"]
                if t < inside[k] or st.get(round(t, 2)) != "lighthouse":
                    continue
                if k in valid and t > valid[k]:
                    break
                tot += 1
                v += any(l[0] == "thief" and l[1] == k and l[6] for l in fr["labs"])
            vis[k not in valid][0] += v; vis[k not in valid][1] += tot
    W = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
    rw = 400 * sum(W.get(k, 0) * (v[1] + v[2]) / v[0] for k, v in by.items() if v[0])
    print(f"== {d}: nights {sum(v[0] for v in by.values())} | " + " | ".join(f"crew {k}: {v[0]} n, {v[1]} missed + {v[2]} FA" for k, v in sorted(by.items()))
          + f" | re-weighted {rw:.1f} per 2000 | FA kinds {dict(fa_kind)} | coverage {np.mean(cov) if cov else float('nan'):.3f}")
    print(f"   crew men in the picture after coming in (lighthouse, until report): missed {vis[True][0] / max(1, vis[True][1]):.0%} of {vis[True][1]} frames,"
          f" reported {vis[False][0] / max(1, vis[False][1]):.0%} of {vis[False][1]} | events {dict(ev)}")
