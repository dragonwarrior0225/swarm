"""Stand-off night patrol, who is lost (development analysis on the h1 v213 and h3 v215 flights):
per man: lookout or worker, when he came in against when the way in was found, how far he was from the drone while it
stood off, when he first heard it, and whether he was reported (and from where).
  python3 dbg/an1207/funnel_so.py [dark|dim|moon|all]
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

def load(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    return r if "truth_reports" in r else None

men = []
for d, s, cls in sets:
    r = load(f"c40/{d}/{s}.json")
    if r is None or r.get("mode") != "night":
        continue
    tl = r["timeline"]
    valid = {q["who"]["thief"]: q for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    hole = next((e for e in r["nlog"] if e["what"] == "hole"), None)
    ret = next((e for e in r["nlog"] if e["what"] in ("retreat", "stay")), None)
    reps = [e for e in r["nlog"] if e["what"] == "report"]
    loop_t = next((x["t"] for x in r["nframes"] if x["stage"] != "lighthouse"), 1e9)
    for k in range(int(r["threats"])):
        st = r["stages"].get(str(k), {})
        role = "lookout" if any("lookout" in a for a in st) else "worker"
        rows = [(row[0], np.array(row[1][:2]), row[2 + k]) for row in tl if len(row) > 2 + k and row[2 + k] is not None]
        t_in = next((t for t, _d, m in rows if m[3]), None)
        gone = [t for t, _d, m in rows if m[3]]
        hear = r["hear"].get(str(k), {})
        fh = hear.get("first_hear")
        # while the drone stood off (lighthouse stage, after the way in was found): his distance to it
        d_so = [m[6] for t, _d, m in rows if m[3] and hole is not None and hole["t"] + 15 <= t < loop_t]
        from_hole = [float(np.hypot(m[0] - hole["xy"][0], m[1] - hole["xy"][1])) for t, _d, m in rows if m[3] and hole is not None and hole["t"] + 15 <= t < loop_t]
        v = valid.get(k)
        men.append(dict(cls=cls, seed=s, d=d, k=k, role=role, crew=int(r["threats"]), got=v is not None, t_rep=v["t"] if v else None,
                        rep_stage=("lighthouse" if v and v["t"] < loop_t else "loop") if v else None,
                        t_in=t_in, hole_t=hole["t"] if hole else None, loop_t=loop_t,
                        d_so=float(np.median(d_so)) if d_so else None, d_so_min=float(np.min(d_so)) if d_so else None,
                        from_hole=float(np.median(from_hole)) if from_hole else None,
                        hear_t=fh["t"] if fh else None, hear_dist=fh["dist"] if fh else None, reach=fh["reach"] if fh else None,
                        base=fh["base"] if fh else None, react=fh["reaction"] if fh else None, seen_before=fh["seen_before"] if fh else None,
                        hear_stage=("lighthouse" if fh and fh["t"] < loop_t else "loop") if fh else None))
json.dump(men, open("dbg/an1207/funnel_so_rows.json", "w"))
N = len(men); miss = [m for m in men if not m["got"]]
print(f"{which}: men {N}, reported {N - len(miss)} ({100 * (N - len(miss)) / N:.1f} %), missed {len(miss)}")
def tab(name, key, rows=men):
    print(f"\n{name}")
    groups = collections.defaultdict(list)
    for m in rows:
        groups[key(m)].append(m)
    for g in sorted(groups, key=lambda g: str(g)):
        sel = groups[g]
        print(f"  {str(g):34s} men {len(sel):4d}  missed {sum(not m['got'] for m in sel):3d}  ({100 * np.mean([not m['got'] for m in sel]):5.1f} %)")
tab("by role", lambda m: m["role"])
tab("by role and crew size", lambda m: (m["role"], min(m["crew"], 4)))
tab("came in before / after the way in was found", lambda m: "no hole found" if m["hole_t"] is None else "never in" if m["t_in"] is None else
    "in > 10 s before hole found" if m["t_in"] < m["hole_t"] - 10 else "in within 10 s of it" if m["t_in"] < m["hole_t"] + 10 else "in later")
def band(x, edges, fmt="{}-{}"):
    if x is None: return "none"
    for a, b in zip(edges[:-1], edges[1:]):
        if a <= x < b: return fmt.format(a, b)
    return f">={edges[-1]}"
tab("median distance from the drone while it stood off (m)", lambda m: band(m["d_so"], [0, 50, 62, 68, 75, 90, 120, 400]))
tab("worker: median distance from the way in while the drone stood off", lambda m: band(m["from_hole"], [0, 8, 16, 30, 50, 80, 400]), [m for m in men if m["role"] == "worker"])
tab("lookout: median distance from the drone while it stood off", lambda m: band(m["d_so"], [0, 50, 62, 68, 75, 90, 120, 400]), [m for m in men if m["role"] == "lookout"])
tab("first heard the drone", lambda m: "never" if m["hear_t"] is None else m["hear_stage"] + (" seen before" if m["seen_before"] else " NOT seen before"))
tab("reported from", lambda m: m["rep_stage"])
tab("missed men: first heard", lambda m: "never" if m["hear_t"] is None else m["hear_stage"] + " -> " + str(m["react"]), miss)
reach = [m["reach"] for m in men if m["reach"] is not None]
print("\nhearing reach of the men who heard it (m): percentiles 5/25/50/75/95", np.round(np.percentile(reach, [5, 25, 50, 75, 95]), 1), "| share over 45 m:", round(float(np.mean(np.array(reach) > 45)), 3))
