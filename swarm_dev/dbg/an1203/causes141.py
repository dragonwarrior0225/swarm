"""Remaining mistakes of a night candidate by cause, weighted to the natural mix (per 2000 seeds = 400 night theft seeds),
from its funnel logs (collect132) on the stratified queue.   python causes141.py DIRS
Missed men: the first stage of the funnel he failed (as funnel.py), with how long he was inside and whether he ran/hid.
False alarms: verdict | report path | identity rule."""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
CAND = {"thermal": 0.35, "ncol": 0.5, "day": 0.35}
base = {}
for b in "a100,f5_v100,f6_v100,f5e_v100,f6e_v100,h5_v100,fn_v100".split(","):
    for f in glob.glob(f"c40/{b}/*.json"):
        base.setdefault(os.path.basename(f)[:-5], f)
smoke = set(open("c40/smoke140.txt").read().split())
pop = {}
for ln in open("c40/queue_x135n.txt"):
    seed = ln.split()[2]
    b = json.load(open(base[seed]))
    pop[seed] = "e" if not b["threats"] else "m" if b["missed"] + b["fa"] > 0 else "c"
N = collections.Counter(pop.values()); p_m = N["m"] / (N["m"] + N["c"])
runs = {}
for d in sys.argv[1].split(","):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)[:-5]
        if s in pop and s not in smoke and pop[s] != "e":
            try: runs[s] = json.load(open(f))
            except Exception: pass
n = collections.Counter(pop[s] for s in runs)
W = {"m": 400 * p_m / max(1, n["m"]), "c": 400 * (1 - p_m) / max(1, n["c"])}
print("seeds", dict(n), "weight per seed", {k: round(v, 2) for k, v in W.items()})
miss, fa, raw = collections.Counter(), collections.Counter(), collections.Counter()
ex = collections.defaultdict(list)
men_tot = 0.0
for s, r in runs.items():
    w = W[pop[s]]
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    paths = r.get("rep_paths") or []
    for i, q in enumerate(r["truth_reports"]):
        if q["verdict"] == "valid": continue
        p = paths[i] if i < len(paths) else None
        key = f"FA {q['verdict']} | {p[0] if p else '?'} | {p[2] if p and len(p) > 2 else ''}"
        fa[key] += w; raw[key] += 1; ex[key].append((s[:8], q["t"]))
    for k, st in r["stages"].items():
        k = int(k)
        if sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
        men_tot += w
        if k in got: continue
        tl = [(row[0], row[2 + k]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
        ins = [(t, m) for t, m in tl if m[3] == 1]
        if not ins:
            c = "0 never inside per timeline"
        else:
            dur = len(ins)
            frames = [(wd, m) for wd in r["wide"] for m in wd["men"] if m[0] == k]
            fin = [(wd, m) for wd, m in frames if m[3] == 1 and max(m[1], m[2]) >= 8]
            reads = [x for x in r["reads"] if x.get("true") == k]
            reads_in = [x for x in reads if x.get("inside")]
            hid = any("hide" in (m[5] or "") or "hide" in m[2] for t, m in ins)
            ran = any("run" in (m[5] or "") or "run" in m[2] for t, m in ins)
            bad = [q for q in r["truth_reports"] if q["verdict"] in ("no_object", "not_threat") ]
            if dur <= 15: c = "S inside <= 15 s"
            elif not fin: c = "1 never in a wide frame while inside (>=8 px)"
            else:
                det = [(wd, m) for wd, m in fin if len(m) > 6 and m[5] in (0, 1) and m[6] >= CAND[wd["net"]] and (m[5] == 0 or m[6] >= 0.45)]
                plain = [(wd, m) for wd, m in fin if wd["net"] == "thermal" and len(m) > 6 and m[5] == 0 and m[6] >= 0.85]
                if not det: c = "2 in frames, never detected at candidate score"
                elif not reads:
                    trk = [(wd, m) for wd, m in det if len(m) > 8]
                    held = [(wd, m) for wd, m in trk if m[10] is not None]
                    if not trk: c = "3a detected, no track near him"
                    elif len(held) >= 0.5 * len(trk): c = "3b detected, track held as a reported man (no close-up)"
                    else: c = "3c detected, free track, no close-up of him"
                    if plain: c += f" [plain thermal]"
                elif not reads_in: c = "4 close-up only while outside the fence"
                else:
                    rep_ok = [x for x in reads_in if x.get("p", 0) >= 0.6]
                    if any(isinstance(x.get("who"), int) for x in reads_in): c = "5 confirmed, taken for an already reported man"
                    elif any(x.get("unsure") for x in reads_in): c = "6 confirmed, left unsure"
                    elif any(x.get("deferred") or x.get("partial") for x in reads_in): c = "7 confirmed, deferred/partial"
                    elif not rep_ok: c = "8 close-up score under the report threshold"
                    else: c = "9 other"
                    if plain and c[0] in "678": c += " [plain thermal]"
            c += " (ran)" if ran else " (hid)" if hid else ""
        miss[c] += w; raw[c] += 1; ex[c].append((s[:8], k))
tm, tf = sum(miss.values()), sum(fa.values())
print(f"night theft: men {men_tot:.0f} per 400 seeds | missed {tm:.1f} + FA {tf:.1f} = {tm + tf:.1f} mistakes per 2000 seeds")
agg = collections.Counter(); aggr = collections.Counter()
for c, v in miss.items(): agg[c.split(" (")[0].split(" [")[0]] += v; aggr[c.split(" (")[0].split(" [")[0]] += raw[c]
print("MISSED by stage (weighted per 2000 | raw count):")
for c, v in sorted(agg.items()): print(f"   {c:58s} {v:5.1f} | {aggr[c]:3d}")
print("MISSED, full detail:")
for c, v in sorted(miss.items(), key=lambda z: -z[1]): print(f"   {c:78s} {v:5.1f} | {raw[c]:3d}   {ex[c][:5]}")
print("FALSE ALARMS:")
for c, v in sorted(fa.items(), key=lambda z: -z[1]): print(f"   {c:58s} {v:5.1f} | {raw[c]:3d}   {ex[c][:6]}")
json.dump({k: v for k, v in ex.items()}, open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/causes141_ex.json", "w"))
