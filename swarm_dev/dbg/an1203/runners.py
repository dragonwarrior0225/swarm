"""Runners: every man with a 'run' reaction in the logs - got or missed, seconds from first hearing to leaving, and what
the agent had in that window.  python runners.py DIRS [show]"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
show = len(sys.argv) > 2
tot = collections.Counter(); rows = []
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["threats"]: continue
        rep = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q["who"]: rep.setdefault(q["who"]["thief"], q["t"])
        for k, st in r["stages"].items():
            k = int(k)
            tl = [(row[0], row[2 + k], row[1]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
            ins = [(t, m, dr) for t, m, dr in tl if m[3] == 1]
            if not ins: continue
            tot["men inside"] += 1
            ran = [t for t, m, dr in ins if "run" in (m[5] or "") or "run" in m[2]]
            h = (r["hear"].get(str(k)) or {})
            fh = h.get("first_hear") or {}
            if not ran:
                tot["non-runner men"] += 1; tot["non-runner got"] += (k in rep); continue
            t_in0, t_out = ins[0][0], ins[-1][0]
            t_run = ran[0]; t_hear = fh.get("t")
            got = k in rep
            tot["runners"] += 1; tot["runners got"] += got
            before = got and rep[k] <= t_run
            tot["runners reported before running"] += bool(before)
            tot["runners reported while running"] += bool(got and not before)
            if got: continue
            frames = [(wd, m) for wd in r["wide"] for m in wd["men"] if m[0] == k and m[3] == 1 and max(m[1], m[2]) >= 8]
            fr_before = [x for x in frames if x[0]["t"] < (t_hear or t_run)]
            fr_after = [x for x in frames if x[0]["t"] >= (t_hear or t_run)]
            reads = [x for x in r["reads"] if x.get("true") == k]
            rd_in = [x for x in reads if x.get("inside")]
            work = t_run - t_in0
            key = "entry (ran within 15 s of stepping in)" if work <= 15 else "at work"
            tot[f"missed runner: {key}"] += 1
            tot[f"missed runner: {key}: had a close-up inside p>=0.6"] += any(x.get("p", 0) >= 0.6 for x in rd_in)
            tot[f"missed runner: {key}: seen inside before hearing"] += bool(fr_before)
            rows.append(f"{str(r['seed'])[:8]} man {k} crew {r['threats']} in {t_in0:.0f} hear {t_hear} run {t_run:.0f} out {t_out:.0f} (run lasts {t_out - t_run:.0f} s) bolts {fh.get('bolts')} hear dist {fh.get('dist')} reach {fh.get('reach')} | frames inside before hearing {len(fr_before)} after {len(fr_after)} | reads {[(x['t'], round(x.get('p', 0), 2), int(bool(x.get('inside'))), x.get('why'), x.get('who') if isinstance(x.get('who'), int) else '', 'U' if x.get('unsure') else '', 'D' if x.get('deferred') else '', 'P' if x.get('partial') else '') for x in reads][:6]}")
for k, v in sorted(tot.items()): print(f"  {k:70s} {v}")
if show:
    for x in rows: print(x)
