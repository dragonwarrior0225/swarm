"""Never-zoomed missed men in crews (funnel logs): what did the agent hold about them?
For each such man: frames he was in (inside the fence), frames his own net found him (score >= 0.35 / 0.5), and what the
agent's track nearest his true place was in those frames: none / free (no man, zoomable) / held as a reported man /
dead / spent (zooms used up).  Also how far he stood from the nearest mate then.
  python nz_crew.py [DIRS] [moonlit|dim|dark|day|night]"""
import json, glob, os, sys, collections, math
import numpy as np
sys.path.insert(0, "/root/swarm_dev/dbg/an1203"); os.chdir("/root/swarm_dev")
from causes_split import cause
DIRS = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
WHICH = sys.argv[2] if len(sys.argv) > 2 else "moonlit"
lux = json.load(open("c40/moon_lux.json"))
def cls(r, s):
    if not r["night"]: return "day"
    v = lux[s][0]
    return "dark" if v < 0.0111 else "dim" if v < 0.0226 else "moonlit"
rows = []; nseed = 0; allmiss = collections.Counter()
for D in DIRS.split(","):
    for f in glob.glob(f"c40/{D}/*.json"):
        s = os.path.basename(f)[:-5]
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if not r.get("threats") or "wide" not in r or (r["night"] and s not in lux): continue
        c = cls(r, s)
        if not (c == WHICH or (WHICH == "night" and c != "day")) or r["threats"] < 2: continue
        nseed += 1
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        rep_t = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        tl = r["timeline"]; T = np.array([row[0] for row in tl])
        for th, st in r["stages"].items():
            k = int(th)
            if k in got or sum(c2 for s2, c2 in st.items() if not s2.startswith("out:")) == 0: continue
            ca = cause(r, k); allmiss[ca] += 1
            if ca != "never zoomed": continue
            fr = collections.Counter(); kinds = collections.Counter(); mate_d = []; feeds = collections.Counter(); sizes = []
            for w in r["wide"]:
                for m in w["men"]:
                    if m[0] != k or not m[3]: continue
                    fr["in frame"] += 1; feeds[w["feed"]] += 1; sizes.append(max(m[1], m[2]))
                    if m[6] >= 0.35: fr["found >= 0.35"] += 1
                    if m[6] >= 0.5: fr["found >= 0.5"] += 1
                    if len(m) > 8:
                        man, zooms, dead = m[10], m[11], m[12]
                        kind = "held as a reported man" if man is not None else "dead" if dead else "spent (zooms >= 3)" if zooms >= 3 else "free track"
                    else:
                        kind = "no track"
                    kinds[kind] += 1
                    row = tl[int(np.argmin(np.abs(T - w["t"])))]
                    me = row[2 + k]
                    if me is not None:
                        ds = [math.hypot(o[0] - me[0], o[1] - me[1]) for j, o in enumerate(row[2:]) if j != k and o is not None]
                        if ds: mate_d.append(min(ds))
            inside_s = sum(1 for row in tl if row[2 + k] is not None and row[2 + k][3])
            react = sorted({row[2 + k][5] for row in tl if row[2 + k] is not None and row[2 + k][5]})
            rows.append(dict(seed=s[:10], man=k, crew=r["threats"], inside_s=inside_s, frames=fr["in frame"], f35=fr["found >= 0.35"], f50=fr["found >= 0.5"],
                             kinds=dict(kinds), mate=round(float(np.median(mate_d)), 1) if mate_d else None, feeds=dict(feeds), size=round(float(np.median(sizes)), 0) if sizes else None,
                             react=react, n_reported=len(got)))
print(f"{WHICH} crew seeds with funnel logs: {nseed}; missed men by cause: {dict(allmiss)}")
print(f"never zoomed: {len(rows)} men")
agg = collections.Counter()
for x in rows:
    top = max(x["kinds"], key=x["kinds"].get) if x["kinds"] else "never in a frame while inside"
    if x["frames"] and x["f35"] == 0: top = "in frames but never found by the net"
    agg[top] += 1
print("main state of the track at his place:", dict(agg))
print("median distance to the nearest mate (m) while in frame:", sorted(x["mate"] for x in rows if x["mate"] is not None))
for x in sorted(rows, key=lambda x: -x["frames"]):
    print("  ", x)
