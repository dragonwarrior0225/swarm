"""Men seen OUTSIDE the fence before they step in (the trigger of a fence stand-off): how often, how long before entry,
was the drone within earshot at step-in, and their fate, weighted to the natural mix.  python entry_seen.py DIRS"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"): base.setdefault(os.path.basename(f)[:-5], f)
smoke = set(open("c40/smoke140.txt").read().split())
pop = {}
for ln in open("c40/queue_x135n.txt"):
    seed = ln.split()[2]; b = json.load(open(base[seed]))
    pop[seed] = "e" if not b["threats"] else "m" if b["missed"] + b["fa"] > 0 else "c"
N = collections.Counter(pop.values()); p_m = N["m"] / (N["m"] + N["c"])
runs = {}
for d in sys.argv[1].split(","):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)[:-5]
        if s in pop and s not in smoke and pop[s] != "e": runs[s] = json.load(open(f))
n = collections.Counter(pop[s] for s in runs)
W = {"m": 400 * p_m / n["m"], "c": 400 * (1 - p_m) / n["c"]}
T = collections.Counter(); R = collections.Counter(); seeds_trig = 0.0
lead = []
for s, r in runs.items():
    w = W[pop[s]]
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    trig_seed = False
    for k, st in r["stages"].items():
        k = int(k)
        tl = [(row[0], row[2 + k], row[1]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
        ins = [(t, m, dr) for t, m, dr in tl if m[3] == 1]
        if not ins: continue
        t_in = ins[0][0]
        fr = [(wd, m) for wd in r["wide"] for m in wd["men"] if m[0] == k and wd["t"] < t_in and m[3] == 0]
        plain = [wd["t"] for wd, m in fr if wd["net"] == "thermal" and len(m) > 6 and m[5] == 0 and m[6] >= 0.85]
        det = [wd["t"] for wd, m in fr if len(m) > 6 and m[5] == 0 and m[6] >= 0.5]
        zoomed = [x["t"] for x in r["reads"] if x.get("true") == k and x["t"] < t_in and x.get("p", 0) >= 0.6]
        h = (r["hear"].get(str(k)) or {}).get("first_hear") or {}
        heard_at_entry = h.get("t") is not None and h["t"] <= t_in + 3
        ran = any("run" in (m[5] or "") or "run" in m[2] for t, m, dr in ins)
        hid = any("hide" in (m[5] or "") or "hide" in m[2] for t, m, dr in ins)
        short = len(ins) <= 15
        trig = (len(plain) >= 2 and t_in - plain[1] >= 2) or (zoomed and t_in - zoomed[0] >= 2)
        key = "trigger" if trig else "seen (weak)" if det else "not seen outside"
        fate = "got" if k in got else "missed"
        T[(key, fate)] += w; R[(key, fate)] += 1
        T[(key, "heard at entry", fate)] += w * heard_at_entry
        if fate == "missed":
            T[(key, "missed", "short stay" if short else "ran" if ran else "hid" if hid else "other")] += w
            R[(key, "missed", "short stay" if short else "ran" if ran else "hid" if hid else "other")] += 1
        if trig:
            trig_seed = True
            t0 = min([plain[1]] if len(plain) >= 2 else [1e9]) if not zoomed else min(zoomed[0], plain[1] if len(plain) >= 2 else 1e9)
            lead.append(t_in - t0)
    seeds_trig += w * trig_seed
print("seeds", dict(n), "| theft seeds with a trigger, per 400 night theft seeds:", round(seeds_trig, 1))
for k, v in sorted(T.items(), key=lambda z: str(z)): print(f"   {str(k):62s} {v:6.1f} per 2000   raw {R.get(k, '')}")
lead.sort(); print("lead time (s) from trigger to stepping in: n", len(lead), "quartiles", [round(lead[int(q * (len(lead) - 1))], 1) for q in (0, .1, .25, .5, .75, .9, 1)])
