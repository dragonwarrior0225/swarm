"""Identity swaps of reported men's tracks in the replay (v228 rules), and what precedes them.
For every frame where a reported track (man M, truly thief k) is joined to a detection, the detection's true man j (IoU >= 0.3).
A swap = first frame where j != k after >= 2 frames on k. Per frame of reported tracks we log simple cues:
  gap  : seconds since the track's previous detection
  big  : the box is taller/wider than one man (hm > 2.15 or wide)
  bigp : a big box on this track within the last 3 s
  riv  : another live track (not joined this frame) inside the gate (one man behind the other)
  near : distance to the nearest other detection of this frame (m)
  dh   : box height change against the track's last box (px ratio)
and whether the frame is a swap (j != k for the first time) -> precision of simple cut rules.
  python3 dbg/an1208/swap_scan.py AGENT_DIR RP.json [PROCS]   (RP.json: replay result on k223 for the flight list)"""
import importlib.util, json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir, rp = sys.argv[1], sys.argv[2]
procs = int(sys.argv[3]) if len(sys.argv) > 3 else 8
os.environ["SP_N_DEBUG"] = "0"
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
RES = json.load(open(rp))


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def run(x):
    if x["cls"] == "empty":
        return None
    r = json.load(open(f"c40/{x['d']}/{x['seed']}.json"))
    P = object.__new__(A.NightPatrol)
    P.reset()
    truth = {q["t"]: q for q in r["tframes"]}
    reported = set()
    rows = []
    last = {}          # track id -> (t, box h, big_t)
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
            c, s, x0, y0, x1, y1, xx, yy, rr, _tid, other, _why, hm, inb, lo, hi = q
            xy = np.array([xx, yy], dtype=np.float64)
            g = xy - eye[:2]
            g = g / max(1e-6, float(np.hypot(*g)))
            o = dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=float(rr), dep=0.0, tr=None,
                     other=float(other), hm=float(hm), inb=float(inb), in_lo=float(lo), in_hi=float(hi), why=None, g=g)
            o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
            seen.append(o)
        labs = (truth.get(t) or {}).get("labs") or []
        live_before = {tr["id"]: tr for tr in P.tracks if not tr["dead"]}
        P._associate(seen, t)
        P._ledger(seen, t)
        P._choose(seen, t, float(fr["hag"]))
        joined = {o["tr"]["id"] for o in seen if o["tr"] is not None}
        for o in seen:
            tr = o["tr"]
            if tr is None or not tr["reported"] or tr["man"] is None:
                continue
            M = P.men[tr["man"]]
            who = M.get("who")
            if not who or who[0] != "valid":
                continue
            best = max(labs, key=lambda l: iou(o["box"], l[2:6]), default=None)
            j = int(best[1]) if (best is not None and best[0] == "thief" and iou(o["box"], best[2:6]) >= 0.3) else None
            x0, y0, x1, y1 = o["box"]
            h = y1 - y0
            big = o["hm"] > A.N_MAX_MAN_M or (x1 - x0) * A.N_PIX * o["r"] > A.N_MAX_WIDE_M
            lt = last.get(tr["id"])
            gap = t - lt[0] if lt else 0.0
            dh = h / lt[1] if lt and lt[1] > 0 else 1.0
            bigp = bool(lt and lt[2] is not None and t - lt[2] <= 3.0)
            riv = 0
            for k2, tr2 in live_before.items():
                if k2 == tr["id"] or k2 in joined or tr2["dead"]:
                    continue
                if float(np.hypot(*(tr2["xy"] - o["xy"]))) <= A.N_GATE_M + A.N_GATE_R * o["r"] + A.N_GATE_V * max(0.0, t - tr2["t"]):
                    riv += 1
            near = min((float(np.hypot(*(q["xy"] - o["xy"]))) for q in seen if q is not o), default=99.0)
            hist = tr.setdefault("_whos", [])
            on_k = sum(1 for w in hist[-6:] if w == who[1])
            swap = j is not None and j != who[1] and on_k >= 2 and not tr.get("_swapped")
            if swap:
                tr["_swapped"] = True
            if j is not None:
                hist.append(j)
            rows.append((x["seed"][:10], int(x["threats"]), tr["id"], round(t, 1), int(swap), j == who[1] if j is not None else None,
                         round(gap, 2), int(big), int(bigp), riv, round(near, 1), round(dh, 2), round(o["s"], 2), round(o["r"], 1)))
            last[tr["id"]] = (t, h, t if big else (lt[2] if lt else None))
        for _fid, o in P.queue[:2]:
            tr = o["tr"]
            if (tr["reported"] and not o.get("force")) or P.reports >= A.MAX_REPORTS:
                continue
            M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
            P.men.append(M)
            tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]
            P.reports += 1
            best, bi = None, 0.5
            for l in labs:
                vv = iou(o["box"], l[2:6])
                if vv >= bi:
                    best, bi = l, vv
            if best is None:
                M["who"] = ("no_object", None)
            elif best[0] != "thief":
                M["who"] = ("wrong_class", None)
            elif int(best[1]) in reported:
                M["who"] = ("repeat", int(best[1]))
            else:
                M["who"] = ("valid", int(best[1]))
                reported.add(int(best[1]))
    return rows


if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(procs) as pool:
        rows = [r for z in pool.map(run, RES, chunksize=2) if z for r in z]
    json.dump(rows, open("dbg/an1208/swap_rows.json", "w"))
    n = len(rows); sw = [r for r in rows if r[4]]
    print(f"reported-track frames {n}, swaps {len(sw)} on {len({(r[0], r[2]) for r in sw})} tracks (crews 2+: {sum(1 for r in sw if r[1] >= 2)})")
    def rule(name, f):
        sel = [r for r in rows if f(r)]
        k = sum(r[4] for r in sel)
        print(f"   {name:40s}: fires {len(sel):6d} frames, swaps among them {k:4d} ({k / max(1, len(sel)):.1%}), swaps caught {k / max(1, len(sw)):.0%}")
    rule("all", lambda r: True)
    rule("gap > 0.6 s", lambda r: r[6] > 0.6)
    rule("big box now", lambda r: r[7] == 1)
    rule("big box in last 3 s", lambda r: r[8] == 1)
    rule("rival track in the gate", lambda r: r[9] >= 1)
    rule("other figure within 3 m", lambda r: r[10] <= 3.0)
    rule("box height change > 25%", lambda r: abs(r[11] - 1) > 0.25)
    rule("(big or bigp) and other within 3 m", lambda r: (r[7] or r[8]) and r[10] <= 3.0)
    rule("rival and gap > 0.6", lambda r: r[9] >= 1 and r[6] > 0.6)
    rule("bigp and not big now (merge ended)", lambda r: r[8] == 1 and r[7] == 0)
    rule("bigp, not big, other within 3 m", lambda r: r[8] == 1 and r[7] == 0 and r[10] <= 3.0)
