"""Time of the who-is-who code per thermal frame, replayed on logged flights (one process, so the numbers are honest).
   python3 dbg/an1207/time_trk.py AGENT_DIR "FLAGS" [N_FLIGHTS]"""
import importlib.util, json, os, sys, time, random
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir, envs = sys.argv[1], sys.argv[2]
nfl = int(sys.argv[3]) if len(sys.argv) > 3 else 120
for kv in [e for e in envs.split(",") if e]:
    k, v = kv.split("=", 1); os.environ[k] = v
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
h1 = json.load(open("c40/confirm161.json"))
seeds = [("h1_v213", s) for s in h1["moon_theft_dev"] + h1["dark_theft_fresh"] + h1["dim_theft_fresh"]]
random.Random(1).shuffle(seeds)
ts, worst = [], []
for d, seed in seeds[:nfl]:
    try: r = json.load(open(f"c40/{d}/{seed}.json"))
    except Exception: continue
    if r.get("mode") != "night": continue
    P = object.__new__(A.NightPatrol); P.reset()
    for fr in r["nframes"]:
        t = fr["t"]; P.frame_id += 1; P.queue = []; P.tf = t
        eye = np.asarray(fr["eye"], dtype=np.float64); P.eye = eye; P.stage = fr["stage"]
        seen = []
        for q in fr["dets"]:
            c, s, x0, y0, x1, y1, x, y, rr, _tid, other, _why, hm, inb, lo, hi = q
            xy = np.array([x, y], dtype=np.float64); g = xy - eye[:2]; g = g / max(1e-6, float(np.hypot(*g)))
            o = dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=float(rr), dep=0.0, tr=None,
                     other=float(other), hm=float(hm), inb=float(inb), in_lo=float(lo), in_hi=float(hi), why=None, g=g)
            o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
            seen.append(o)
        t0 = time.perf_counter()
        P._associate(seen, t); P._ledger(seen, t); P._choose(seen, t, float(fr["hag"]))
        dt = (time.perf_counter() - t0) * 1e3
        ts.append(dt)
        if dt > 5.0: worst.append((round(dt, 1), len(seen), sum(1 for tr in P.tracks if not tr["dead"]), seed[:10], t))
        for _fid, o in P.queue[:2]:
            tr = o["tr"]
            if tr["reported"] and not o.get("force"): continue
            M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
            P.men.append(M); tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]; P.reports += 1
ts = np.array(ts)
print(agent_dir, envs, "| frames", len(ts), "| ms per frame: median %.2f  p99 %.2f  p99.9 %.2f  max %.1f" % (np.median(ts), np.percentile(ts, 99), np.percentile(ts, 99.9), ts.max()))
print("  frames over 5 ms:", len(worst), sorted(worst, reverse=True)[:8])
