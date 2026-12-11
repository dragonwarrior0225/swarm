"""v135 logs (FAR_NOW on): every repeat, the first report of that man (far-now or not), and the identity record of the
repeat's close-up (rule, candidate rows: man, look d, distance, time).   python farnow_rep.py DIRS"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
C = collections.Counter()
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["threats"]: continue
        reps = r["truth_reports"]; paths = r.get("rep_paths") or []
        rreads = [x for x in r["reads"] if x.get("report")]
        zi = 0; first = {}
        seq = []
        for i, q in enumerate(reps):
            p = paths[i] if i < len(paths) else None
            x = None
            if p and p[0] == "zoom":
                x = rreads[zi] if zi < len(rreads) else None; zi += 1
            seq.append((q, p, x))
        for q, p, x in seq:
            k = (q.get("who") or {}).get("thief")
            if q["verdict"] == "valid":
                first[k] = (q, p, x); C["valid"] += 1
                if x is not None and x.get("far_now"): C["valid far-now"] += 1
                continue
            if q["verdict"] != "repeat": C[q["verdict"]] += 1; continue
            q0, p0, x0 = first.get(k, (None, None, None))
            fn = bool(x0 is not None and x0.get("far_now"))
            C["repeat after far-now first report" if fn else "repeat, other"] += 1
            if x is None:
                print(str(r["seed"])[:8], "repeat t", q["t"], "path", p, "first", None if q0 is None else (q0["t"], p0)); continue
            rng0 = None if x0 is None else round(math.hypot(x0["xy"][0] - x0["drone"][0], x0["xy"][1] - x0["drone"][1]))
            d0 = None if x0 is None else round(math.hypot(x["xy"][0] - x0["xy"][0], x["xy"][1] - x0["xy"][1]), 1)
            tx = None if x0 is None or not x0.get("true_xy") or not x.get("true_xy") else round(math.hypot(x["true_xy"][0] - x0["true_xy"][0], x["true_xy"][1] - x0["true_xy"][1]), 1)
            err0 = None if x0 is None or not x0.get("true_xy") else round(math.hypot(x0["xy"][0] - x0["true_xy"][0], x0["xy"][1] - x0["true_xy"][1]), 1)
            print(f"{str(r['seed'])[:8]} man {k} FAR-NOW first {fn} | first t {None if q0 is None else q0['t']} range {rng0} place error {err0} | repeat t {q['t']} why {x.get('why')} p {round(x.get('p', 0), 2)} | dt {None if q0 is None else round(q['t'] - q0['t'], 1)} agent places apart {d0} m, truly moved {tx} m")
            print("       vs", x.get("vs"), "cands", [[round(v, 2) if isinstance(v, float) else v for v in c[:8]] for c in (x.get("cands") or [])][:3], "far_now", x.get("far_now"), "blind", x.get("blind"))
print(dict(C))
