"""Features of a held-back candidate figure for 'is this a man not yet reported?' (agent state only, no truth).
Used by replay_id.py (RP_FEAT=1 dumps them, RP_MODEL=pickle uses a fitted model in the loop)."""
import numpy as np

NAMES = ["n_rep", "n_fig", "n_rep_vis", "n_seen_men", "ratio1", "ratio2", "n_explain", "d1", "dt1", "r", "hm", "s", "inb",
         "age", "hits", "born_in", "entry", "out_n", "n_notmen", "slow", "speed", "again", "unsure_ago", "mix_n",
         "n_entered", "entered_minus_rep", "tf", "stage", "why", "since_rep", "tall", "near_fig", "h_med", "h_diff1"]
WHY = {"held": 0, "wait": 1, "mixed": 2, "crowded": 3}


def feats(P, A, o, seen, tf):
    tr = o["tr"]
    men_fig = [q for q in seen if q["tr"] is not None and q["c"] == 0 and q["p"] >= 0.35 and q["p"] > q["d"]]
    v = A.N_V_WALK if P._slow(tr) else A.N_V_RUN
    notmen = tr.get("notmen") or ()
    rat = []
    for M in P.men:
        if M["seen"] == P.frame_id or M["id"] in notmen:
            continue
        d = float(np.hypot(*(o["xy"] - M["xy"])))
        dt = max(0.0, tf - M["t"])
        reach = A.N_REACH_M + A.N_REACH_R * o["r"] + v * dt
        rat.append((d / max(reach, 1e-6), d, dt, M))
    rat.sort(key=lambda x: x[0])
    r1 = rat[0] if rat else (9.0, 99.0, 99.0, None)
    r2 = rat[1][0] if len(rat) > 1 else 9.0
    n_entered = sum(1 for t2 in P.tracks if t2["out_n"] >= 2 or t2.get("ever_out", 0) >= 2)
    last_rep = max((M["rep_t"] for M in P.men), default=-99.0)
    near = min((float(np.hypot(*(q["xy"] - o["xy"]))) for q in seen if q is not o and q["p"] >= 0.3), default=99.0)
    hs = tr.get("hlist") or [o["hm"]]
    h_med = float(np.median(hs))
    h1 = 0.0
    if r1[3] is not None and r1[3].get("h") is not None:
        h1 = abs(h_med - r1[3]["h"])
    return [len(P.men), len(men_fig), sum(1 for q in men_fig if q["tr"]["reported"]), sum(1 for M in P.men if M["seen"] == P.frame_id),
            min(r1[0], 9.0), min(r2, 9.0), sum(1 for x in rat if x[0] <= 1.0), min(r1[1], 99.0), min(r1[2], 99.0), o["r"], o["hm"], o["s"], o["inb"],
            tf - tr["born"], tr["hits"], tr["born_in"], float(bool(tr["entry"])), tr["out_n"], len(notmen), float(P._slow(tr)),
            float(np.hypot(*tr["vel"])), float(bool(tr.get("again"))), min(99.0, tf - tr.get("unsure", -99.0)), tr.get("mix_n", 0),
            n_entered, n_entered - len(P.men), tf, 1.0 if P.stage == "loop" else 0.0, WHY.get(o.get("why"), 4), min(99.0, tf - last_rep),
            tr["tall"], min(near, 99.0), h_med, h1]


def keep_heights(P, seen):
    """Per track: the heights of its sure upright frames; per reported man: the median at report time (kept on M)."""
    for o in seen:
        tr = o["tr"]
        if tr is None:
            continue
        if o["p"] >= 0.8 and o["d"] <= 0.1 and o["hm"] >= 1.3:
            hl = tr.setdefault("hlist", [])
            hl.append(o["hm"])
            del hl[:-30]
        tr["ever_out"] = max(tr.get("ever_out", 0), tr["out_n"])
    for M in P.men:
        if M.get("h") is None and M.get("tid") is not None:
            t2 = next((t for t in P.tracks if t["id"] == M["tid"]), None)
            if t2 is not None and t2.get("hlist"):
                M["h"] = float(np.median(t2["hlist"]))
