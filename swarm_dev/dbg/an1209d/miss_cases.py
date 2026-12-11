"""Each missed man of the day flights with his story: python3 dbg/an1209d/miss_cases.py DIR.. [--cause TEXT]
When he was inside (timeline), how near the drone came while he was inside, every close-up of him."""
import json, glob, sys, os, collections
dirs = [a for a in sys.argv[1:] if not a.startswith("--")]
want = sys.argv[sys.argv.index("--cause") + 1] if "--cause" in sys.argv else ""
tot = collections.Counter()
for d in dirs:
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        j = json.load(open(f))
        if j.get("night") or j["threats"] == 0 or not j.get("reads"):
            continue
        c = j["threats"]
        rep = {tr["who"]["thief"] for tr in j["truth_reports"] if tr["verdict"] == "valid"}
        for m in range(c):
            if m in rep:
                continue
            rs = [r for r in j["reads"] if r.get("true") == m]
            if not rs: k = "never close-up'd"
            else:
                conf = [r for r in rs if r.get("p", 0) >= 0.6 and r.get("inside")]
                confany = [r for r in rs if r.get("p", 0) >= 0.6]
                if not confany: k = "never sure"
                elif not conf: k = "sure only outside"
                elif any(isinstance(r.get("who"), int) for r in conf): k = "held"
                elif any(r.get("who") == "unsure" for r in conf): k = "unsure"
                elif any(r.get("qwait") for r in conf): k = "gate"
                elif any(r.get("deferred") for r in conf): k = "put off"
                elif any(r.get("partial") for r in conf): k = "half hidden"
                else: k = "other"
            tot[k] += 1
            if want and want != k:
                continue
            tl = [(e[0], e[1], e[2 + m]) for e in j["timeline"] if len(e) > 2 + m and e[2 + m]]
            ins = [(t, dr, mm) for t, dr, mm in tl if mm[3]]
            t_in = ins[0][0] if ins else None
            near = min(ins, key=lambda x: x[2][6]) if ins else None
            # times the drone was within 25 m ground range while he was inside
            close = [t for t, dr, mm in ins if ((dr[0] - mm[0]) ** 2 + (dr[1] - mm[1]) ** 2) ** 0.5 < 25]
            runs = []
            for t in close:
                if runs and t - runs[-1][1] <= 2: runs[-1][1] = t
                else: runs.append([t, t])
            st = j["stages"].get(str(m), {})
            hear = j["hear"].get(str(m), {})
            fh = hear.get("first_hear") or {}
            print(f"\n== {k} | seed {str(j['seed'])[:8]} crew {c} man {m} | inside from {t_in} s, {len(ins)} s inside | drone within 25 m while inside: {[(a, b) for a, b in runs]} | nearest {near[2][6] if near else None} m at {near[0] if near else None}")
            print(f"   heard at {fh.get('t')} ({fh.get('reaction')}) | stages {st}")
            print(f"   reports at {[ (tr['t'], tr['verdict'], tr['who'].get('thief') if tr.get('who') else None) for tr in j['truth_reports']]} | landed at {j['timeline'][-1][0]}")
            for r in rs:
                dr = r.get("drone") or [0, 0]; xy = r.get("true_xy") or r.get("xy") or [0, 0]
                rng = ((dr[0] - xy[0]) ** 2 + (dr[1] - xy[1]) ** 2) ** 0.5
                print(f"     t {r['t']:6.1f} p {r.get('p', 0):.2f} inside {r.get('inside')} range {rng:4.1f} who {r.get('who')} why {r.get('why')} iou {r.get('iou')} q {(r.get('ref') or {}).get('q') if isinstance(r.get('ref'), dict) else r.get('ref')} qwait {r.get('qwait')} part {r.get('partial')} def {r.get('deferred')} rep {r.get('report')}")
print("\n", dict(tot))
