"""Per-man timelines of runs made with dbg/collect64.py: was he reported, and had he heard the drone by then?
  python c40/tl.py DIR [DIR...]"""
import json, glob, sys
from collections import Counter, defaultdict
for d in sys.argv[1:]:
    rows = []
    for f in glob.glob(d.rstrip("/") + "/*.json"):
        r = json.load(open(f))
        if "tl" not in r:
            continue
        rep = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q["who"]:
                rep.setdefault(str(q["who"]["thief"]), q["t"])
        for k, e in r["tl"].items():
            if "t_enter" not in e and k not in rep:
                continue            # never came in
            t_rep = rep.get(k)
            first = min([v[0] for key, v in e.items() if key.startswith("f10_")], default=None)
            heard = e.get("t_hear")
            rows.append(dict(night=r["night"], reported=t_rep is not None, reaction=e.get("reaction"), bolts=e.get("bolts"),
                             heard_first=heard is not None and (first is None or heard < first - 0.2),
                             heard_before_report=heard is not None and (t_rep is None or heard < t_rep - 0.2),
                             never_heard=heard is None, never_seen=first is None, react=e.get("react"),
                             at_entry=heard is not None and "t_enter" in e and heard - e["t_enter"] < 1.0,
                             wait=None if (t_rep is None or first is None) else t_rep - first, crew=len(r["tl"])))
    print(d, len(rows), "men")
    for night in (False, True):
        R = [x for x in rows if x["night"] == night]
        if not R:
            continue
        def rate(sel):
            S = [x for x in R if sel(x)]
            return f"{len(S):4d} men, missed {sum(not x['reported'] for x in S):3d} ({100 * sum(not x['reported'] for x in S) / max(1, len(S)):4.1f}%)"
        print("  NIGHT" if night else "  DAY", "all:", rate(lambda x: True))
        print("    heard before first 10 px sighting:", rate(lambda x: x["heard_first"]), "| of them heard at entry:", rate(lambda x: x["heard_first"] and x["at_entry"]))
        print("    seen before he heard (or never heard):", rate(lambda x: not x["heard_first"]))
        print("    reported before he heard:", sum(x["reported"] and not x["heard_before_report"] for x in R), "of", sum(x["reported"] for x in R), "reported")
        for rc in ("work_on", "freeze", "hide", "run"):
            print(f"    {rc:8s}", rate(lambda x: x["reaction"] == rc), "| heard first:", rate(lambda x: x["reaction"] == rc and x["heard_first"]),
                  "| seen first:", rate(lambda x: x["reaction"] == rc and not x["heard_first"]))
        ws = sorted(x["wait"] for x in R if x["wait"] is not None)
        if ws:
            print("    first sighting -> report, s: median", ws[len(ws) // 2], "p75", ws[int(len(ws) * .75)], "p90", ws[int(len(ws) * .9)])
