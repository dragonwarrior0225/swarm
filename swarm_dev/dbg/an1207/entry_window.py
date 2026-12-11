"""Stand-off night patrol: what happened in the half minute after each man stepped in (development analysis).
Per man: was the camera on him, how tall was he in the picture, what the detector gave, and which rule kept the report
back, for the men reported at their entry and for the men never reported.   python3 dbg/an1207/entry_window.py [all|dark|dim|moon]
"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm215.json")); h1 = json.load(open("c40/confirm161.json"))
which = sys.argv[1] if len(sys.argv) > 1 else "all"
sets = []
if which in ("dark", "all"):
    sets += [("h3_v215", s, "dark") for s in plan["dark_theft"]] + [("h1_v213", s, "dark") for s in h1["dark_theft_fresh"]]
if which in ("dim", "all"):
    sets += [("h1_v213", s, "dim") for s in h1["dim_theft_fresh"]]
if which in ("moon", "all"):
    sets += [("h1_v213", s, "moon") for s in h1["moon_theft_dev"]]

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0

def load(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    return r if "truth_reports" in r else None

WIN = 30.0
out = []
for d, s, cls in sets:
    r = load(f"c40/{d}/{s}.json")
    if r is None or r.get("mode") != "night":
        continue
    valid = {q["who"]["thief"]: q for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    hole = next((e for e in r["nlog"] if e["what"] == "hole"), None)
    loop_t = next((x["t"] for x in r["nframes"] if x["stage"] != "lighthouse"), 1e9)
    nf = {x["t"]: x for x in r["nframes"]}
    tl = r["timeline"]
    for k in range(int(r["threats"])):
        rows = [(row[0], row[1], row[2 + k]) for row in tl if len(row) > 2 + k and row[2 + k] is not None]
        t_in = next((t for t, _d, m in rows if m[3]), None)
        if t_in is None:
            continue
        st = r["stages"].get(str(k), {})
        role = "lookout" if any("lookout" in a for a in st) else "worker"
        why = collections.Counter(); px = []; rng = []; frames = 0; in_view = 0; crowd = 0
        for fr in r["tframes"]:
            if not (t_in - 2.0 <= fr["t"] <= t_in + WIN):
                continue
            frames += 1
            lab = [l for l in fr["labs"] if l[0] == "thief" and l[1] == k]
            if not lab:
                continue
            l = lab[0]
            if not l[6]:
                continue                                   # still outside the fence
            in_view += 1; px.append(l[5] - l[3])
            if any(q[0] == "thief" and q[1] != k and iou(q[2:6], l[2:6]) > 0.15 for q in fr["labs"]):
                crowd += 1
            a = nf.get(fr["t"]); det = None
            if a:
                best = max(a["dets"], key=lambda q: iou(q[2:6], l[2:6]), default=None)
                if best is not None and iou(best[2:6], l[2:6]) >= 0.5:
                    det = best; rng.append(best[8])
            if det is None:
                why["not detected"] += 1
            else:
                why[det[11] if det[11] else ("report" if det[9] >= 0 else "?")] += 1
        v = valid.get(k)
        dz = next((m[6] for t, _d, m in rows if t >= t_in), None)
        out.append(dict(cls=cls, seed=s, k=k, role=role, crew=int(r["threats"]), got=v is not None, t_in=t_in,
                        at_entry=bool(v and v["t"] <= t_in + WIN), t_rep=v["t"] if v else None,
                        hole_known=hole is not None and hole["t"] <= t_in, stage="lighthouse" if t_in < loop_t else "loop",
                        frames=frames, in_view=in_view, px=float(np.median(px)) if px else 0.0, r=float(np.median(rng)) if rng else None,
                        crowd=crowd, why=dict(why), drone_m=dz))
json.dump(out, open("dbg/an1207/entry_rows.json", "w"))
print(f"{which}: men who stepped in {len(out)} | reported within {WIN:.0f} s of stepping in {sum(m['at_entry'] for m in out)} | reported later {sum(m['got'] and not m['at_entry'] for m in out)} | never {sum(not m['got'] for m in out)}")
def tab(name, key, rows):
    print(f"\n{name}")
    g = collections.defaultdict(list)
    for m in rows:
        g[key(m)].append(m)
    for kk in sorted(g, key=str):
        sel = g[kk]
        print(f"  {str(kk):46s} men {len(sel):4d} | at entry {100 * np.mean([m['at_entry'] for m in sel]):5.1f} % | later {100 * np.mean([m['got'] and not m['at_entry'] for m in sel]):5.1f} % | never {100 * np.mean([not m['got'] for m in sel]):5.1f} % ({sum(not m['got'] for m in sel)})")
tab("way in known when he stepped in", lambda m: (m["stage"], "hole known" if m["hole_known"] else "hole not yet found"), out)
def view(m):
    if m["in_view"] == 0: return "0 never in the picture while inside"
    if m["in_view"] < 6: return "1 in 1-5 frames"
    if m["in_view"] < 20: return "2 in 6-19 frames"
    return "3 in >= 20 frames"
tab("frames showing him inside in that half minute (of ~64)", view, out)
def size(m):
    if m["in_view"] == 0: return "-"
    p = m["px"]
    return "<14 px" if p < 14 else "14-20 px" if p < 20 else "20-26 px" if p < 26 else "26-35 px" if p < 35 else ">=35 px"
tab("his median height in those frames", size, [m for m in out if m["in_view"] >= 6])
def main_why(m):
    w = {a: b for a, b in m["why"].items() if a != "report"}
    if not w: return "-"
    return max(w, key=w.get)
tab("men seen in >= 6 frames but NOT reported at entry: most frequent blocker", main_why, [m for m in out if m["in_view"] >= 6 and not m["at_entry"]])
tab("... of those, never reported", main_why, [m for m in out if m["in_view"] >= 6 and not m["got"]])
tot = collections.Counter()
for m in out:
    if m["in_view"] >= 6 and not m["at_entry"]:
        tot.update(m["why"])
print("\nframe-level blockers over those men:", dict(tot.most_common()))
tab("bunched (another man's box over his in >= 3 frames)", lambda m: m["crowd"] >= 3, [m for m in out if m["in_view"] >= 6])
tab("role", lambda m: m["role"], out)
