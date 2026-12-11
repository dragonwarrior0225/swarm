"""Funnel summary: per thief, the first stage where he was lost, day and night apart, plus mistakes."""
import json, sys, collections
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f) if l.strip()]
c = collections.Counter(); tot = collections.Counter(); fa = collections.Counter(); mist = 0; thr = 0
req = collections.Counter()
for r in rows:
    tag = "N" if r["night"] else "D"
    found = set(int(x) for x, m in r["men"].items() if "valid" in m["reported"])
    for v in r["verdicts"]:
        if v != "valid":
            fa[(tag, v)] += 1
    mist += r["missed"] + r["fa"]; thr += r["threats"]
    for k, v in r["req"].items():
        req[(tag, k)] += v
    for k in range(r["threats"]):
        m = r["men"].get(str(k))
        tot[tag] += 1
        if m is None:
            stage = "0 never in a main frame inside"
        elif "valid" in m["reported"]:
            stage = "9 reported (valid)"
        elif m["best_p"] >= 0.45:
            if m["held"]:
                stage = "6 confirmed, held as same man"
            elif m["deferred"]:
                stage = "7 confirmed, deferred at fence"
            elif m["reported"]:
                stage = "8 reported but invalid (" + ",".join(m["reported"]) + ")"
            else:
                stage = "5 close-up >= 0.45, not reported (threshold/fuse)"
        elif m["zoomed"]:
            stage = "4 zoomed, close-up score < 0.45"
        elif m["req"]:
            stage = "3 zoom asked, close-up never on him"
        elif m["det_cand"]:
            stage = "2 detected >= cand, never zoomed"
        elif m["det"]:
            stage = "1b detected only below cand"
        elif m["feed"]:
            stage = "1 in detection feed, never detected"
        elif m["other"]:
            stage = "0b only in the other feed"
        else:
            stage = "0 never in a main frame inside"
        c[(tag, stage)] += 1
print(f"{len(rows)} seeds, threats {thr}, mistakes {mist} ({mist / len(rows):.3f}/theft seed)")
for tag in ("D", "N"):
    print(("day" if tag == "D" else "night") + f": {tot[tag]} men")
    for k in sorted(c):
        if k[0] == tag:
            print(f"    {k[1][2:] if k[1][1] == ' ' else k[1][3:]:50} {c[k]:4d}  ({c[k] / max(1, tot[tag]):.1%})")
    print("    false alarms:", {k[1]: v for k, v in fa.items() if k[0] == tag}, " zoom requests on:", {k[1]: v for k, v in req.items() if k[0] == tag})
