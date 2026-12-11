"""Crew men (crew >= 2) on the fresh v223 nights: share of lighthouse-stage frames after entry in which the man is in the
thermal frame (visible), split by missed/reported, and in the loop stage.  python3 dbg/an1208/inframe.py"""
import json, os, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm223.json"))
out = []
for s in plan["stage1_theft"] + plan["stage2_theft"]:
    r = json.load(open(f"c40/k223_t/{s}.json"))
    n = int(r["threats"])
    if n < 2:
        continue
    st = {round(fr["t"], 2): fr["stage"] for fr in r["nframes"]}
    inside = {}
    for row in r["timeline"]:
        for k, m in enumerate(row[2:]):
            if m is not None and m[3] and k not in inside:
                inside[k] = row[0]
    valid = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    for k in range(n):
        if k not in inside:
            continue
        tot = collections.Counter(); vis = collections.Counter(); big = collections.Counter()
        for fr in r["tframes"]:
            t = fr["t"]
            if t < inside[k]:
                continue
            if k in valid and t > valid[k]:
                break
            stage = st.get(round(t, 2), "?")
            tot[stage] += 1
            for l in fr["labs"]:
                if l[0] == "thief" and l[1] == k and l[6]:
                    vis[stage] += 1
                    if l[5] - l[3] >= 20:
                        big[stage] += 1
        out.append(dict(n=n, missed=k not in valid, tot=tot, vis=vis, big=big))
for miss in (True, False):
    sel = [o for o in out if o["missed"] == miss]
    for stage in ("lighthouse", "loop"):
        T = sum(o["tot"][stage] for o in sel); V = sum(o["vis"][stage] for o in sel); B = sum(o["big"][stage] for o in sel)
        print(f"{'missed' if miss else 'reported (until report)'} men {len(sel)} | {stage}: frames {T}, in view {V} ({V / max(T, 1):.0%}), in view and >= 20 px {B} ({B / max(T, 1):.0%})")
    fr = [o["vis"]["lighthouse"] / max(1, o["tot"]["lighthouse"]) for o in sel if o["tot"]["lighthouse"] > 0]
    print("   per man in-view share in lighthouse (quartiles):", np.round(np.percentile(fr, [10, 25, 50, 75, 90]), 2) if fr else None)
