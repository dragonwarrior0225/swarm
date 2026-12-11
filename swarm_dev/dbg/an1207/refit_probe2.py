"""Two narrow 'come nearer' rules, checked on the logged stand-off flights (first trigger per flight and rule).
 REFIT   : a way-in is watched, the drone is at its station, and the unreported person-like figures within NEAR_H m of the watched
           point have all been further than FAR_M over the ground for K frames in W_S s.
 APPROACH: no way-in is watched and a look at a figure ended 'time' (not reported after a full look) while he was further than FAR_M."""
import json, sys, collections
import numpy as np
FAR_M = float(sys.argv[1]) if len(sys.argv) > 1 else 73.5
K = int(sys.argv[2]) if len(sys.argv) > 2 else 6
W_S = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
P_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.4
NEAR_H = float(sys.argv[5]) if len(sys.argv) > 5 else 25.0
J = json.load(open("/root/swarm_dev/dbg/an1207/rp_rows_nw2.json"))
FL = {(x["d"], x["seed"]): x for x in json.load(open("/root/swarm_dev/dbg/an1207/v223_flights.json"))}
out = collections.Counter(); per = []
def who_at(r, t, xy, rep_t):
    e = min(r["timeline"], key=lambda e: abs(e[0] - t)) if r["timeline"] else None
    men = [m for m in (e[2:] if e else []) if isinstance(m, list)]
    best = None
    for k, m in enumerate(men):
        dd = float(np.hypot(m[0] - xy[0], m[1] - xy[1]))
        if best is None or dd < best[1]:
            best = (k, dd, m)
    if best is None or best[1] > 10.0:
        return "no man there", None
    k, dd, m = best
    if k in rep_t and rep_t[k] <= t:
        return "thief already reported", k
    return "unreported thief " + ("inside" if m[3] else "outside") + ("" if k in rep_t else " (never reported)"), k
for j in J:
    r = json.load(open(f"/root/swarm_dev/c40/{j['d']}/{j['seed']}.json"))
    fi = FL.get((j["d"], j["seed"]))
    rep_t = {v["who"]: v["t"] for v in j["verdicts"] if v["verdict"] == "valid"}
    trk_rep = {tr["id"]: tr.get("rep_t") for tr in r["ntracks"]}
    log = [e for e in (r.get("nlog") or []) if isinstance(e, dict)]
    evs = [e for e in log if e.get("what") in ("retreat", "stay", "hole", "hole done", "hole dropped")]
    kind = "theft" if j["threats"] else "empty"
    # ---- REFIT
    hist = []; fired = None; last_near = -1e9
    for fr in r["nframes"]:
        if fr["stage"] != "lighthouse":
            break
        if not fr["hole"]:
            hist = []; continue
        t = fr["t"]; eye = np.array(fr["eye"][:2])
        past = [e for e in evs if e["t"] <= t + 0.3]
        hole = next((e for e in reversed(past) if e["what"] == "hole"), None)
        stn = next((e for e in reversed(past) if e["what"] in ("retreat", "stay")), None)
        if hole is None:
            continue
        arrived = stn is None or stn["what"] == "stay" or stn["t"] < hole["t"] - 0.6 or float(np.hypot(*(np.array(stn["to"]) - eye))) <= 5.0
        if not arrived:
            hist = []; continue
        H = np.array(hole["xy"]); far = []
        for d in fr["dets"]:
            c, s, xy, tid, other = d[0], d[1], np.array(d[6:8]), d[9], d[10]
            if c != 0 or s <= other or s < P_MIN or tid < 0:
                continue
            rt = trk_rep.get(tid)
            if rt is not None and rt <= t:
                continue
            if float(np.hypot(*(xy - H))) > NEAR_H:
                continue
            g = float(np.hypot(*(xy - eye)))
            if g <= 71.5:
                last_near = t
            elif g > FAR_M:
                far.append((xy, g))
        if far:
            hist.append((t, np.mean(np.array([x[0] for x in far]), axis=0), float(np.mean([x[1] for x in far]))))
        hist = [h for h in hist if t - h[0] <= W_S]
        if len(hist) >= K and t - last_near > W_S and hist[-1][0] == t:
            xy = np.median(np.array([h[1] for h in hist]), axis=0)
            fired = (t, xy, float(np.median([h[2] for h in hist])), float(np.hypot(*(xy - H))))
            break
    if fired:
        what, k = who_at(r, fired[0], fired[1], rep_t)
        out[("REFIT", kind, what)] += 1
        per.append(dict(rule="REFIT", d=j["d"], seed=j["seed"], t=fired[0], g=fired[2], off=fired[3], what=what, mist=(fi or {}).get("mist"), n=j["threats"],
                        missed_target=(k is not None and k not in rep_t)))
    # ---- APPROACH
    looks = {}
    trk_xy = collections.defaultdict(list)
    for fr in r["nframes"]:
        eye = np.array(fr["eye"][:2])
        for d in fr["dets"]:
            if d[9] >= 0:
                trk_xy[d[9]].append((fr["t"], np.array(d[6:8]), float(np.hypot(*(np.array(d[6:8]) - eye))), fr["stage"], fr["hole"]))
    for e in log:
        if e.get("what") == "look end" and e.get("why") == "time":
            h = [x for x in trk_xy.get(e["track"], []) if x[0] <= e["t"] + 0.1]
            if not h:
                continue
            t, xy, g, stage, hole = h[-1]
            if stage != "lighthouse" or hole or g <= FAR_M or t > 200.0:
                continue
            what, k = who_at(r, t, xy, rep_t)
            out[("APPROACH", kind, what)] += 1
            per.append(dict(rule="APPROACH", d=j["d"], seed=j["seed"], t=t, g=g, what=what, mist=(fi or {}).get("mist"), n=j["threats"],
                            missed_target=(k is not None and k not in rep_t)))
            break
print(f"FAR_M {FAR_M} K {K} W_S {W_S} P_MIN {P_MIN} NEAR_H {NEAR_H}")
for k in sorted(out):
    print("  ", k, out[k])
for rule in ("REFIT", "APPROACH"):
    f = [p for p in per if p["rule"] == rule]
    if f:
        th = [p for p in f if p["n"]]
        print(f"   {rule}: {len(f)} flights ({len(th)} theft), time pct {np.percentile([p['t'] for p in f], [10, 50, 90]).round(0)}, range pct {np.percentile([p['g'] for p in f], [10, 50, 90]).round(0)}"
              f" | replay mistakes in those theft flights: {sum(p['mist'] or 0 for p in th)} | target is a man never reported: {sum(p['missed_target'] for p in f)}")
json.dump(per, open("/tmp/claude-0/-workspace/4f0303d0-78c2-4634-b7c0-66288019697e/scratchpad/refit2.json", "w"))
