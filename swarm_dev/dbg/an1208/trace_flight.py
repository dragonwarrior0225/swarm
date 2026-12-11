"""Trace one logged flight through the agent's tracker frame by frame: per detection its truth man, track id, reported
flag and why.   python3 dbg/an1208/trace_flight.py AGENT_DIR DIR SEED T0 T1 ["SP_X=1,..."]"""
import importlib.util, json, os, sys
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir, d, seed, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
for kv in [e for e in (sys.argv[6] if len(sys.argv) > 6 else "").split(",") if e]:
    k, v = kv.split("=", 1)
    os.environ[k] = v
os.environ["SP_N_DEBUG"] = "0"
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


r = json.load(open(f"c40/{d}/{seed}.json"))
P = object.__new__(A.NightPatrol)
P.reset()
truth = {x["t"]: x for x in r["tframes"]}
reported = set()
for fr in r["nframes"]:
    t = fr["t"]
    P.frame_id += 1
    P.queue = []
    P.tf = t
    eye = np.asarray(fr["eye"], dtype=np.float64)
    P.eye = eye
    P.stage = fr["stage"]
    seen = []
    for q in fr["dets"]:
        c, s, x0, y0, x1, y1, x, y, rr, _tid, other, _why, hm, inb, lo, hi = q
        xy = np.array([x, y], dtype=np.float64)
        g = xy - eye[:2]
        g = g / max(1e-6, float(np.hypot(*g)))
        o = dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=float(rr), dep=0.0, tr=None,
                 other=float(other), hm=float(hm), inb=float(inb), in_lo=float(lo), in_hi=float(hi), why=None, g=g)
        o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
        seen.append(o)
    labs = (truth.get(t) or {}).get("labs") or []
    P._associate(seen, t)
    nl = len(P.log)
    P._ledger(seen, t)
    P._choose(seen, t, float(fr["hag"]))
    if t0 <= t <= t1:
        tl = [(l[1], round((l[2] + l[4]) / 2), round(l[5] - l[3])) for l in labs if l[0] == "thief" and l[6]]
        parts = []
        for o in seen:
            best = max(labs, key=lambda l: iou(o["box"], l[2:6]), default=None)
            who = f"T{best[1]}" if best is not None and best[0] == "thief" and iou(o["box"], best[2:6]) >= 0.3 else "-"
            tr = o["tr"]
            parts.append(f"{who}:s{o['s']:.2f}:tr{tr['id'] if tr else None}{'R' + str(tr['man']) if tr and tr['reported'] else ''}"
                         f":{o['why'] or ''}@({o['xy'][0]:.0f},{o['xy'][1]:.0f})")
        ev = [e for e in P.log[nl:] if e.get("what") == "again"]
        men = " ".join(f"M{M['id']}({M['xy'][0]:.0f},{M['xy'][1]:.0f} t{M['t']:.0f}{' tid' + str(M['tid']) if M['tid'] is not None else ''})" for M in P.men)
        print(f"t {t:6.1f} {fr['stage'][:5]} truth {tl} | {'  '.join(parts)} | {men}{' AGAIN ' + str(ev) if ev else ''}")
    for _fid, o in P.queue[:2]:
        tr = o["tr"]
        if tr["reported"] or P.reports >= A.MAX_REPORTS:
            continue
        M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
        P.men.append(M)
        tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]
        P.reports += 1
        best = max(labs, key=lambda l: iou(o["box"], l[2:6]), default=None)
        print(f"   >>> t {t:.1f} REPORT tr{tr['id']} as M{M['id']} -> truth {best[:2] if best is not None and iou(o['box'], best[2:6]) >= 0.5 else None} proof {o.get('proof')}")
