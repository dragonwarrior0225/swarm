"""Frame-by-frame trace of the who-is-who rules replayed on one logged flight (development).
  python3 dbg/an1207/replay_trace.py AGENT_DIR "SP_X=1,.." DIR SEED [T0 T1]
Per thermal frame and per man: judge box height (I inside / o outside), then the replayed detection on him: score, track,
r = track reported, the rule that kept the report back (OK = reported or free to report), and the proof."""
import importlib.util, json, os, sys
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir, envs, d, seed = sys.argv[1:5]
for kv in [e for e in envs.split(",") if e]:
    k, v = kv.split("=", 1)
    os.environ[k] = v
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
r = json.load(open(f"c40/{d}/{seed}.json"))
n = int(r["threats"])
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
tl = r["timeline"]
t_in = [next((row[0] for row in tl if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]), None) for k in range(n)]
ts = [t for t in t_in if t is not None]
t0 = float(sys.argv[5]) if len(sys.argv) > 5 else min(ts) - 4
t1 = float(sys.argv[6]) if len(sys.argv) > 6 else max(ts) + 24
print("seed", seed, "crew", n, "stepped in", t_in, "| real valid", sorted({q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}))
print("stages", {k: {a: b for a, b in list(v.items())[:9]} for k, v in r["stages"].items()})
P = object.__new__(A.NightPatrol); P.reset()
truth = {x["t"]: x for x in r["tframes"]}
reported = set()
for fr in r["nframes"]:
    t = fr["t"]
    P.frame_id += 1; P.queue = []; P.tf = t
    eye = np.asarray(fr["eye"], dtype=np.float64); P.eye = eye; P.stage = fr["stage"]
    seen = []
    for q in fr["dets"]:
        c, s, x0, y0, x1, y1, x, y, rr, _tid, other, _why, hm, inb, lo, hi = q
        xy = np.array([x, y], dtype=np.float64); g = xy - eye[:2]; g = g / max(1e-6, float(np.hypot(*g)))
        o = dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=float(rr), dep=0.0, tr=None,
                 other=float(other), hm=float(hm), inb=float(inb), in_lo=float(lo), in_hi=float(hi), why=None, g=g)
        o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
        seen.append(o)
    P._associate(seen, t); P._ledger(seen, t); P._choose(seen, t, float(fr["hag"]))
    labs = (truth.get(t) or {}).get("labs") or []
    events = []
    for _fid, o in P.queue[:2]:
        tr = o["tr"]
        if (tr["reported"] and not o.get("force")) or P.reports >= A.MAX_REPORTS:
            continue
        M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
        P.men.append(M); tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]; P.reports += 1
        best = max(labs, key=lambda l: iou(o["box"], l[2:6]), default=None)
        ok = best is not None and iou(o["box"], best[2:6]) >= 0.5
        who = (best[0], best[1], "in" if best[6] else "OUT") if ok else None
        verdict = "no_object" if not ok else "wrong_class" if best[0] != "thief" else "not_threat" if not best[6] else "REPEAT" if best[1] in reported else "valid"
        if verdict == "valid":
            reported.add(best[1])
        events.append(f"REPORT t{tr['id']} -> man {M['id']} = {who} {verdict} proof={o.get('proof')}")
    if t0 <= t <= t1:
        cells, used = [], set()
        for k in range(n):
            lab = next((l for l in labs if l[0] == "thief" and l[1] == k), None)
            if lab is None:
                cells.append(f"{'-':34s}"); continue
            best = max(enumerate(seen), key=lambda q: iou(q[1]["box"], lab[2:6]), default=None)
            txt = f"{lab[5] - lab[3]:3.0f}px{'I' if lab[6] else 'o'}"
            if best is not None and iou(best[1]["box"], lab[2:6]) >= 0.3:
                o = best[1]; used.add(best[0]); tr = o["tr"]
                txt += f" {'D' if o['c'] == 1 else 'p'}{o['s']:.2f} t{tr['id']:<3d}{'r' if tr['reported'] else ' '}{'e' if tr['entry'] else ' '}o{tr['out_n']:<2d} {str(o['why'] or 'OK')[:5]:5s} {o['in_lo']:5.1f}"
                if tr.get("notmen"):
                    txt += " x" + "".join(str(m) for m in sorted(tr["notmen"]))
            cells.append(f"{txt:34s}")
        ex = [o for i, o in enumerate(seen) if i not in used]
        extra = (" +" + " ".join(f"{'D' if o['c'] == 1 else 'p'}{o['s']:.2f}t{o['tr']['id']}{'r' if o['tr']['reported'] else ''},{str(o['why'] or 'OK')[:5]}" for o in ex[:3])) if ex else ""
        led = " ".join(f"M{M['id']}@{t - M['t']:.0f}s" for M in P.men)
        print(f"{t:6.1f} | " + " | ".join(cells) + extra + (f"  [{led}]" if led else "") + ("  <== " + "; ".join(events) if events else ""))
