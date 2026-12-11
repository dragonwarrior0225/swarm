"""Later crew members still missed under the v223 rules: where did the 'followed in from outside' proof go?
   python3 dbg/an1207/entry_diag.py [AGENT_DIR] [-v]"""
import importlib.util, json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "v223"
verbose = "-v" in sys.argv
os.environ["SP_N_DEBUG"] = "0"
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
J = json.load(open("dbg/an1207/rp_v223.json"))
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0
cats = collections.Counter(); ex = collections.defaultdict(list)
for j in J:
    n = j["threats"]; got = set(j["valid"])
    if n < 2 or len(got) == n: continue
    r = json.load(open(f"c40/{j['d']}/{j['seed']}.json"))
    tl = r["timeline"]
    t_in = {}
    for k in range(n):
        e = next((row for row in tl if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]), None)
        if e is not None: t_in[k] = e[0]
    if not t_in: continue
    first = min(t_in.values())
    want = [k for k in t_in if k not in got and t_in[k] > first]
    if not want: continue
    P = object.__new__(A.NightPatrol); P.reset()
    truth = {x["t"]: x for x in r["tframes"]}
    hist = {k: [] for k in want}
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
        for _fid, o in P.queue[:2]:
            tr = o["tr"]
            if (tr["reported"] and not o.get("force")) or P.reports >= A.MAX_REPORTS: continue
            M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
            P.men.append(M); tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]; P.reports += 1
        labs = (truth.get(t) or {}).get("labs") or []
        for k in want:
            if not (t_in[k] - 14.0 <= t <= t_in[k] + 25.0): continue
            lab = next((l for l in labs if l[0] == "thief" and l[1] == k), None)
            if lab is None:
                hist[k].append((t, None)); continue
            best = max(seen, key=lambda q: iou(q["box"], lab[2:6]), default=None)
            if best is None or iou(best["box"], lab[2:6]) < 0.3:
                hist[k].append((t, dict(px=lab[5] - lab[3], inside=bool(lab[6]), det=False))); continue
            tr = best["tr"]
            hist[k].append((t, dict(px=lab[5] - lab[3], inside=bool(lab[6]), det=True, tid=tr["id"], entry=bool(tr["entry"]), out_n=tr["out_n"], rep=bool(tr["reported"]),
                                    why=best["why"], p=best["p"], d=best["d"], hi=best["in_hi"], lo=best["in_lo"], inb=best["inb"], hm=best["hm"], s=best["s"], c=best["c"])))
    for k in want:
        H = [(t, h) for t, h in hist[k] if h is not None]
        out = [(t, h) for t, h in H if not h["inside"]]; ins = [(t, h) for t, h in H if h["inside"]]
        out_det = [(t, h) for t, h in out if h["det"] and h["p"] >= 0.4 and h["p"] > h["d"]]
        if len(out) == 0: cat = "A never in the picture outside (12 s before)"
        elif len(out_det) < 2: cat = "B in the picture outside but found a person < 2 times"
        elif max(h["out_n"] for t, h in out_det) < 2:
            sure = sum(1 for t, h in out_det if h["hi"] <= -0.5)
            cat = "C found outside, but not 'surely outside' twice on one track" + (" (never surely outside)" if sure == 0 else "")
        else:
            # had the proof outside: what happened inside?
            ins_det = [(t, h) for t, h in ins if h["det"]]
            proofed = [(t, h) for t, h in ins_det if h["entry"] and h["out_n"] >= 2 and not h["rep"]]
            if not ins_det: cat = "D proof outside, never detected inside (25 s)"
            elif any(h["rep"] for t, h in ins_det[:6]): cat = "E proof outside, his figure inside sits on a reported man's track"
            elif not proofed: cat = "F proof outside, lost on stepping in (track broken or changed)"
            else:
                whys = collections.Counter(str(h["why"]) for t, h in proofed)
                cat = "G proof kept inside, blocked there by: " + min(whys, key=lambda w: ["None", "wait", "held", "mixed", "crowded", "hits", "short", "small", "edge", "fence", "height", "big", "dog", "dock", "score"].index(w) if w in ["None", "wait", "held", "mixed", "crowded", "hits", "short", "small", "edge", "fence", "height", "big", "dog", "dock", "score"] else 99)
        cats[cat] += 1; ex[cat].append((j["d"], j["seed"], k, t_in[k]))
        if verbose and cat.startswith(("F", "C")):
            print(cat, j["d"], j["seed"][:12], "man", k, "in at", t_in[k])
            for t, h in H:
                if t_in[k] - 6 <= t <= t_in[k] + 8:
                    print(f"   {t:6.1f} {'I' if h['inside'] else 'o'} {h['px']:3.0f}px " + (f"t{h['tid']:<3d}{'e' if h['entry'] else ' '}o{h['out_n']:<2d}{'r' if h['rep'] else ' '} {'p' if h['c'] == 0 else 'D'}{h['s']:.2f} hi {h['hi']:5.1f} lo {h['lo']:5.1f} {h['why']}" if h["det"] else "no detection"))
json.dump({c: [list(x) for x in v] for c, v in ex.items()}, open("/root/swarm_dev/dbg/an1207/entry_diag.json", "w"))
for c, v in sorted(cats.items()):
    print(f"{v:3d}  {c}   e.g. {ex[c][0][0]} {ex[c][0][1][:12]} man {ex[c][0][2]}")
print(sum(cats.values()))
