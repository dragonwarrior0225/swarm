"""Where each missed man was lost (v100, funnel logs c40/fn_v100): per missed man, the first stage of the funnel he
failed, day / night.  python3 funnel.py [DIR]"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
CAND = {"thermal": 0.35, "ncol": 0.5, "day": 0.35}
res = {True: collections.Counter(), False: collections.Counter()}
ex = collections.defaultdict(list)
nseed = collections.Counter(); same = diff = 0
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); s = os.path.basename(f)[:-5]
    night = r["night"]; nseed[night] += 1
    # is the rerun identical to the logged v100 run?
    for d0 in ("a100", "f5_v100", "f6_v100", "h5_v100"):
        f0 = f"c40/{d0}/{s}.json"
        if os.path.exists(f0):
            r0 = json.load(open(f0))
            if r0["verdicts"] == r["verdicts"] and r0["missed"] == r["missed"]: same += 1
            else: diff += 1
            break
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    for k, st in r["stages"].items():
        k = int(k)
        if k in got or sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
        # seconds inside, and how he spent them
        tl = [(row[0], row[2 + k]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
        ins = [(t, m) for t, m in tl if m[3] == 1]
        if not ins:
            res[night]["0 never inside per timeline"] += 1; continue
        t_in0, t_in1 = ins[0][0], ins[-1][0]
        frames = [(w, m) for w in r["wide"] for m in w["men"] if m[0] == k]
        fin = [(w, m) for w, m in frames if m[3] == 1 and max(m[1], m[2]) >= 8]
        reads = [x for x in r["reads"] if x.get("true") == k]
        reads_in = [x for x in reads if x.get("inside")]
        hid = any("hide" in (m[5] or "") or "hide" in m[2] for t, m in ins)
        ran = any("run" in (m[5] or "") or "run" in m[2] for t, m in ins)
        tag = " (hid)" if hid else " (ran)" if ran else ""
        if not fin:
            c = "1 never in a wide frame while inside (>=8 px)"
        else:
            det = [(w, m) for w, m in fin if len(m) > 6 and m[5] in (0, 1) and m[6] >= CAND[w["net"]] and (m[5] == 0 or m[6] >= 0.45)]
            if not det:
                c = "2 in frames, never detected at candidate score"
            elif not reads:
                trk = [(w, m) for w, m in det if len(m) > 8]
                held = [(w, m) for w, m in trk if m[10] is not None]
                if not trk: c = "3a detected, no track near him"
                elif len(held) >= 0.5 * len(trk): c = "3b detected, his track held as a reported man (no close-up)"
                else:
                    hag_ok = [(w, m) for w, m in trk if 12 <= w["hag"] <= 21.5 and m[10] is None]
                    c = "3c detected, free track, no close-up asked" if hag_ok else "3d detected only outside report height"
            elif not reads_in:
                c = "4 close-up only while outside the fence"
            else:
                rep_ok = [x for x in reads_in if x.get("p", 0) >= 0.6]
                if any(isinstance(x.get("who"), int) for x in reads_in): c = "5 confirmed, taken for an already reported man"
                elif any(x.get("unsure") for x in reads_in): c = "6 confirmed, left unsure"
                elif any(x.get("deferred") or x.get("partial") for x in reads_in): c = "7 confirmed, deferred/partial"
                elif not rep_ok: c = "8 close-up score under the report threshold"
                else: c = "9 other"
        res[night][c + tag] += 1
        ex[(night, c)].append((s, k))
print("seeds", dict(nseed), "rerun identical to logged v100:", same, "differ:", diff)
for night in (False, True):
    tot = sum(res[night].values())
    print("NIGHT" if night else "DAY", "missed men", tot)
    agg = collections.Counter()
    for c, v in res[night].items(): agg[c.split(" (")[0]] += v
    for c, v in sorted(agg.items()):
        sub = {t: res[night].get(c + t, 0) for t in ("", " (hid)", " (ran)")}
        print(f"   {c:62s} {v:4d}   plain {sub['']:3d}  hid {sub[' (hid)']:3d}  ran {sub[' (ran)']:3d}")
json.dump({f"{k[0]}|{k[1]}": v for k, v in ex.items()}, open("/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad/funnel_ex.json", "w"))
