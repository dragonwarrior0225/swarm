"""Men inside <= 15 s (missed): what the agent had of them.  python short_stay.py DIRS [MAXDUR]"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
MAXD = int(sys.argv[2]) if len(sys.argv) > 2 else 15
tot = collections.Counter()
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["threats"]: continue
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for k, st in r["stages"].items():
            k = int(k)
            tl = [(row[0], row[2 + k], row[1]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
            ins = [(t, m, dr) for t, m, dr in tl if m[3] == 1]
            if not ins or len(ins) > MAXD: continue
            tot["short men"] += 1
            if k in got: tot["short men got"] += 1; continue
            t0, t1 = ins[0][0], ins[-1][0]
            frames = [(wd, m) for wd in r["wide"] for m in wd["men"] if m[0] == k]
            fin = [(wd, m) for wd, m in frames if m[3] == 1]
            fbig = [(wd, m) for wd, m in fin if max(m[1], m[2]) >= 8]
            th = [(wd, m) for wd, m in fbig if wd["net"] == "thermal"]
            plain = [(wd, m) for wd, m in th if len(m) > 6 and m[5] == 0 and m[6] >= 0.80]
            det = [(wd, m) for wd, m in fbig if len(m) > 6 and m[5] in (0, 1) and m[6] >= 0.35]
            before = [(wd, m) for wd, m in frames if wd["t"] < t0 and max(m[1], m[2]) >= 8]
            bplain = [(wd, m) for wd, m in before if wd["net"] == "thermal" and len(m) > 6 and m[5] == 0 and m[6] >= 0.80]
            reads = [x for x in r["reads"] if x.get("true") == k]
            h = r["hear"].get(str(k), {}).get("first_hear") or {}
            dist0 = ins[0][1][6]
            tot["missed"] += 1
            tot["no frame inside"] += (not fbig)
            tot["thermal frame inside"] += bool(th)
            tot["plain thermal inside"] += bool(plain)
            tot["plain thermal x2 inside"] += (len(plain) >= 2)
            tot["detected inside"] += bool(det)
            tot["seen before entering (>=8px)"] += bool(before)
            tot["plain thermal before entering"] += bool(bplain)
            tot["close-up of him"] += bool(reads)
            print(f"{str(r['seed'])[:8]} man {k} crew {r['threats']} inside {t0:.0f}-{t1:.0f} ({len(ins)} s) dist at entry {dist0:.0f} m heard t {h.get('t')} d {h.get('dist')} reach {h.get('reach')} stage {h.get('stage')} bolts {h.get('bolts')} | frames in {len(fin)} (>=8px {len(fbig)}, thermal {len(th)}, plain {len(plain)}, det {len(det)}) before {len(before)} (plain th {len(bplain)}) reads {len(reads)} {[ (x['t'], x.get('p'), x.get('inside'), x.get('why')) for x in reads][:3]}")
print(dict(tot))
