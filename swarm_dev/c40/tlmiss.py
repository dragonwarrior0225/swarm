"""Per-man timelines (dbg/collect64.py runs) of the men a run missed: when he came in, heard the drone (and how far it
was), reacted, was first in a frame, left; and the close-ups of him.  python c40/tlmiss.py DIR [all]"""
import json, glob, sys
from collections import Counter
show_all = len(sys.argv) > 2
C = Counter()
for f in sorted(glob.glob(sys.argv[1].rstrip("/") + "/*.json")):
    r = json.load(open(f))
    if "tl" not in r:
        continue
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    for k, e in r["tl"].items():
        if "t_enter" not in e:
            continue
        rep = int(k) in got
        first = min([v[0] for key, v in e.items() if key.startswith("f_")], default=None)
        first10 = min([v[0] for key, v in e.items() if key.startswith("f10_")], default=None)
        heard = e.get("t_hear")
        inside_s = (e.get("t_out") or e.get("t_gone") or 390.0) - e["t_enter"]
        reads = [x for x in r["reads"] if x.get("true") == int(k)]
        cls = ("never in a frame" if first is None else
               "heard before first frame" if heard is not None and heard < first - 0.2 else "in a frame before he heard")
        C[(rep, e.get("reaction"), cls)] += 1
        if rep and not show_all:
            continue
        fr = {key: v for key, v in e.items() if key.startswith("f")}
        print(f"{r['seed'] % 100000:6d} {'N' if r['night'] else 'D'} crew {r['threats']} man {k} {'REP' if rep else 'MISS'} "
              f"{e.get('reaction')}{' bolt' if e.get('bolts') else ''} hear_m {e.get('hear_m')} | in {e['t_enter']} "
              f"out {e.get('t_out')} ({inside_s:.0f} s) heard {heard} at {e.get('d_hear')} m, react {e.get('t_react')} "
              f"{e.get('react')} | first frame {first} first10 {first10} | {cls}")
        print("      frames", fr)
        print("      reads", [(x["t"], x.get("inside"), x.get("why"), x.get("who"), x.get("p_same")) for x in reads][:6])
print()
for k, v in sorted(C.items(), key=lambda kv: (kv[0][1] or "", kv[0][2], kv[0][0])):
    print(k, v)
