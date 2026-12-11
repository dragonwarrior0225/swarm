"""Frames where a crew man the replay never reports is held back ('held'): which reported man explains him, and is that
reported man in the picture (and detected) on that frame?   python3 dbg/an1208/held_who.py AGENT_DIR RP.json [PROCS]
(RP.json = a replay_id.py result of the same agent on k223, to know who was missed and who each man M really is)."""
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
ALL = os.environ.get("HW_ALL", "0") == "1"      # every held report-quality frame (not only missed crew men): rows


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def run(x):
    if x["cls"] == "empty" or (x["threats"] < 2 and not ALL):
        return None
    missed = set(range(x["threats"])) - set(x["valid"])
    if not missed and not ALL:
        return None
    rows = []
    r = json.load(open(f"c40/{x['d']}/{x['seed']}.json"))
    P = object.__new__(A.NightPatrol)
    P.reset()
    truth = {q["t"]: q for q in r["tframes"]}
    reported = set()
    out = collections.Counter()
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
        P._associate(seen, t)
        P._ledger(seen, t)
        P._choose(seen, t, float(fr["hag"]))
        for o in seen:
            if o.get("why") != "held" or o["s"] < 0.8 or o["box"][3] - o["box"][1] < 20:
                continue
            best = max(labs, key=lambda l: iou(o["box"], l[2:6]), default=None)
            if ALL:
                if best is None or iou(o["box"], best[2:6]) < 0.5:
                    kind = "nothing"
                elif best[0] != "thief" or not best[6]:
                    kind = "other"
                else:
                    kind = "reported man" if int(best[1]) in reported else "NEW man"
                tr = o["tr"]
                v = A.N_V_WALK if P._slow(tr) else A.N_V_RUN
                notmen = tr.get("notmen") or ()
                expl = [M for M in P.men if M["tid"] != tr["id"] and M["seen"] != P.frame_id and M["id"] not in notmen
                        and float(np.hypot(*(o["xy"] - M["xy"]))) <= A.N_REACH_M + A.N_REACH_R * o["r"] + v * max(0.0, t - M["t"])]
                own = any(M["tid"] == tr["id"] for M in P.men)
                if expl and not own:
                    d = min(float(np.hypot(*(o["xy"] - M["xy"]))) for M in expl)
                    dt = min(t - M["t"] for M in expl)
                    rows.append((x["seed"][:10], int(x["threats"]), tr["id"], round(t, 1), kind, round(d, 1), round(dt, 1), int(P._slow(tr)), len(expl), round(t - tr["born"], 1)))
                continue
            if best is None or iou(o["box"], best[2:6]) < 0.5 or best[0] != "thief" or not best[6] or int(best[1]) not in missed:
                continue
            tr = o["tr"]
            v = A.N_V_WALK if P._slow(tr) else A.N_V_RUN
            notmen = tr.get("notmen") or ()
            for M in P.men:
                if M["tid"] == tr["id"]:
                    out["his own track is a reported man's (taken)"] += 1
                    break
                if M["seen"] == P.frame_id or M["id"] in notmen:
                    continue
                if float(np.hypot(*(o["xy"] - M["xy"]))) <= A.N_REACH_M + A.N_REACH_R * o["r"] + v * max(0.0, t - M["t"]):
                    who = (M.get("who") or (None, None))
                    if who[0] != "valid":
                        out[f"explained by a false report ({who[0]})"] += 1
                        break
                    lab = next((l for l in labs if l[0] == "thief" and int(l[1]) == who[1]), None)
                    if lab is None:
                        out["explainer out of the picture"] += 1
                    else:
                        det = max(seen, key=lambda q: iou(q["box"], lab[2:6]), default=None)
                        if det is None or iou(det["box"], lab[2:6]) < 0.5:
                            out["explainer in the picture, not detected"] += 1
                        elif det["s"] < A.N_SURE_P or det["p"] <= 2.0 * det["d"]:
                            out["explainer in the picture, detected unsure"] += 1
                        else:
                            out["explainer in the picture, detected sure (track not his)"] += 1
                    break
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
    return dict(rows=rows) if ALL else dict(out)


if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(procs) as pool:
        res = [z for z in pool.map(run, RES, chunksize=2) if z]
    if ALL:
        rows = [r for z in res for r in z["rows"]]
        json.dump(rows, open("dbg/an1208/held_all.json", "w"))
        print("held report-quality frames (all men):", len(rows), "->", "dbg/an1208/held_all.json")
        sys.exit(0)
    tot = collections.Counter()
    for z in res:
        tot.update(z)
    n = sum(tot.values())
    print(f"held report-quality frames of missed crew men: {n}")
    for k, v in tot.most_common():
        print(f"   {k}: {v} ({v / max(1, n):.0%})")
