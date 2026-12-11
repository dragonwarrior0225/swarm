"""Would a 'come nearer to a far unreported figure' rule fire on the logged stand-off flights, and on what?
   python3 dbg/an1207/refit_probe.py [P_MIN] [FAR_M] [K] [W_S] [IN_MAX]
A trigger: in the lighthouse stage, drone settled (moved < 2 m in 3 s), a person-like figure (p >= P_MIN, p > dog score) on a
track not yet reported, further than FAR_M over the ground, inside-by in [-30, IN_MAX], in at least K frames of the last W_S
seconds (same track), and no unreported person-like figure (p >= 0.5) nearer than 71.5 m in the last 3 s."""
import json, sys, math, collections
import numpy as np
P_MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
FAR_M = float(sys.argv[2]) if len(sys.argv) > 2 else 76.0
K = int(sys.argv[3]) if len(sys.argv) > 3 else 6
W_S = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0
IN_MAX = float(sys.argv[5]) if len(sys.argv) > 5 else 999.0
J = json.load(open("/root/swarm_dev/dbg/an1207/rp_rows_nw2.json"))
FL = {(x["d"], x["seed"]): x for x in json.load(open("/root/swarm_dev/dbg/an1207/v223_flights.json"))}
out = collections.Counter(); per = []
for j in J:
    r = json.load(open(f"/root/swarm_dev/c40/{j['d']}/{j['seed']}.json"))
    fi = FL.get((j["d"], j["seed"]))
    tl = {round(e[0], 1): e for e in r["timeline"]}
    rep_t = {v["who"]: v["t"] for v in j["verdicts"] if v["verdict"] == "valid"}          # replay (v223 rules) report times
    trk_rep = {tr["id"]: tr.get("rep_t") for tr in r["ntracks"]}                           # flown report time per track
    hist = collections.defaultdict(list); eyes = []; near_t = -1e9; fired = None
    evs = [e for e in (r.get("nlog") or []) if isinstance(e, dict) and e.get("what") in ("retreat", "stay", "hole", "hole done", "hole dropped")]
    for fr in r["nframes"]:
        if fr["stage"] != "lighthouse":
            break
        t = fr["t"]; eye = np.array(fr["eye"][:2]); eyes.append((t, eye))
        past = [e for e in evs if e["t"] <= t]
        stn = next((e for e in reversed(past) if e["what"] in ("retreat", "stay")), None)
        if fr["hole"]:
            arrived = stn is not None and (stn["what"] == "stay" or float(np.hypot(*(np.array(stn["to"]) - eye))) <= 5.0)
            state = "A way-in watched, at station"
        else:
            arrived = t >= 20.0
            state = "B no way-in watched" if not past else "C after a way-in was dropped/done"
        still = arrived and all(float(np.hypot(*(e - eye))) < 2.0 for tt, e in eyes if t - tt <= 3.0)
        if not arrived:
            hist.clear()
        for d in fr["dets"]:
            c, s, xy, tid, other, inb = d[0], d[1], np.array(d[6:8]), d[9], d[10], d[13]
            if c != 0 or s <= other or tid < 0:
                continue
            rt = trk_rep.get(tid)
            if rt is not None and rt <= t:
                continue
            g = float(np.hypot(*(xy - eye)))
            if s >= 0.5 and g <= 71.5:
                near_t = t
            if s >= P_MIN and g > FAR_M and -30.0 <= inb <= IN_MAX:
                hist[tid].append((t, xy, g, s))
        if not still or t - near_t <= 3.0:
            continue
        for tid, h in hist.items():
            rec = [x for x in h if t - x[0] <= W_S]
            if len(rec) >= K and rec[-1][0] == t:
                fired = (t, tid, np.median(np.array([x[1] for x in rec]), axis=0), float(np.median([x[2] for x in rec])), state)
                break
        if fired:
            break
    kind = "theft" if j["threats"] else "empty"
    if not fired:
        out[(kind, "no trigger")] += 1
        per.append(dict(d=j["d"], seed=j["seed"], fired=False)); continue
    t, tid, xy, g, hole = fired
    e = min(r["timeline"], key=lambda e: abs(e[0] - t)) if r["timeline"] else None
    men = [m for m in (e[2:] if e else []) if isinstance(m, list)]
    who, dist = None, None
    for k, m in enumerate(men):
        dd = float(np.hypot(m[0] - xy[0], m[1] - xy[1]))
        if dist is None or dd < dist:
            who, dist = k, dd
    if who is None or dist > 10.0:
        what = "no man there"
    else:
        inside = men[who][3] if len(men[who]) > 3 else None
        what = "thief already reported" if (who in rep_t and rep_t[who] <= t) else ("unreported thief" + (" inside" if inside else " outside") + ("" if who in rep_t else " (never reported)"))
    out[(kind, hole, what)] += 1
    per.append(dict(d=j["d"], seed=j["seed"], fired=True, t=t, what=what, g=g, hole=hole, xy=[float(xy[0]), float(xy[1])], who=who,
                    mist=(fi or {}).get("mist"), n=j["threats"]))
print(f"P_MIN {P_MIN} FAR_M {FAR_M} K {K} W_S {W_S} IN_MAX {IN_MAX}")
for k in sorted(out):
    print("  ", k, out[k])
f = [p for p in per if p["fired"]]
if f:
    print("   trigger time pct", np.percentile([p["t"] for p in f], [10, 50, 90]).round(0), "| range pct", np.percentile([p["g"] for p in f], [10, 50, 90]).round(0),
          "| states:", dict(collections.Counter(p["hole"] for p in f)))
    print("   theft flights with a trigger: mistakes", sum(p["mist"] or 0 for p in f if p["n"]), "in", sum(1 for p in f if p["n"]), "flights; without:",
          sum((FL[(p["d"], p["seed"])]["mist"]) for p in per if not p["fired"] and (p["d"], p["seed"]) in FL), "in", sum(1 for p in per if not p["fired"] and (p["d"], p["seed"]) in FL))
json.dump(per, open(f"/tmp/claude-0/-workspace/4f0303d0-78c2-4634-b7c0-66288019697e/scratchpad/refit_{P_MIN}_{FAR_M}_{K}_{IN_MAX}.json", "w"))
