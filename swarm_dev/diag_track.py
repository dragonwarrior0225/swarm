"""Attribute missed thieves in a tracked eval log (eval_reports.py output with 'track') to a pipeline stage."""
import json, sys, collections
R = [json.loads(l) for l in open(sys.argv[1])]
C = collections.Counter()
for d in R:
    tr = d.get("track", {})
    ths = list(tr.values())
    stage = collections.Counter()
    for e in ths:
        if e["feed_in"] == 0: stage["never_in_feed" + ("(seen_outside)" if e["feed"] else "")] += 1
        elif e["zoom_in"] == 0: stage["feed_not_zoomed"] += 1
        else: stage["zoomed"] += 1
    unseen = d["threats"] - len(ths)
    if unseen > 0: stage["never_any_frame"] += unseen
    C["threats"] += d["threats"]; C["valid"] += d["valid"]
    for k, v in stage.items(): C[k] += v
    if d["missed"]:
        zs = [round(z["zoom"], 2) for z in d.get("zoom_log", []) if not z.get("report")]
        print(f"{d['seed']} {'N' if d['night'] else 'D'} thr {d['threats']} val {d['valid']} FA {d['false_alarms']} "
              f"stages {dict(stage)} rejected_zoom_scores {zs}")
        for k, e in tr.items():
            print(f"     thief {k}: feed {e['feed']}/{e['feed_in']} h{e['feed_hmax']:.0f}  zoom {e['zoom']}/{e['zoom_in']} h{e['zoom_hmax']:.0f}")
print(dict(C))
