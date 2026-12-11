"""How often the sideways-look trigger (side_req) would fire on logged crew flights (replay, camera path fixed).
  python3 dbg/an1208/side_trig.py AGENT_DIR [PROCS]"""
import importlib.util, json, os, sys
import numpy as np
os.chdir("/root/swarm_dev")
agent_dir = sys.argv[1]; procs = int(sys.argv[2]) if len(sys.argv) > 2 else 8
os.environ["SP_N_DEBUG"] = "0"
spec = importlib.util.spec_from_file_location("agent_replay", os.path.join(agent_dir, "drone_agent.py"))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
plan = json.load(open("c40/confirm223.json"))
SEEDS = plan["stage1_theft"] + plan["stage2_theft"]


def run(seed):
    r = json.load(open(f"c40/k223_t/{seed}.json"))
    if int(r["threats"]) < 2 or r.get("mode") != "night":
        return None
    P = object.__new__(A.NightPatrol); P.reset()
    n_req = 0; first = None
    for fr in r["nframes"]:
        t = fr["t"]; P.frame_id += 1; P.queue = []; P.tf = t
        eye = np.asarray(fr["eye"], dtype=np.float64); P.eye = eye; P.stage = fr["stage"]
        seen = []
        for q in fr["dets"]:
            c, s, x0, y0, x1, y1, xx, yy, rr, _tid, other, _why, hm, inb, lo, hi = q
            xy = np.array([xx, yy], dtype=np.float64); g = xy - eye[:2]; g = g / max(1e-6, float(np.hypot(*g)))
            o = dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=float(rr), dep=0.0, tr=None,
                     other=float(other), hm=float(hm), inb=float(inb), in_lo=float(lo), in_hi=float(hi), why=None, g=g)
            o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
            seen.append(o)
        P._associate(seen, t); P._ledger(seen, t); P._choose(seen, t, float(fr["hag"]))
        if getattr(P, "side_req", None) is not None:
            n_req += 1; first = first or t
            P.side_req = None                       # consumed as _fly would
        for _fid, o in P.queue[:2]:
            tr = o["tr"]
            if (tr["reported"] and not o.get("force")) or P.reports >= A.MAX_REPORTS:
                continue
            M = dict(id=len(P.men), t=t, xy=o["xy"].copy(), tid=tr["id"], seen=P.frame_id, rep_t=t)
            P.men.append(M); tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]; P.reports += 1
    return (seed, int(r["threats"]), n_req, first)


if __name__ == "__main__":
    import multiprocessing as mp
    with mp.Pool(procs) as pool:
        res = [x for x in pool.map(run, SEEDS, chunksize=4) if x]
    print(agent_dir, "crew flights", len(res), "flights with a trigger", sum(1 for x in res if x[2]), "triggers", sum(x[2] for x in res))
