"""Summarise collect200 runs of a night-patrol agent.
  python dbg/n200_summ.py DIR [v]     (v: per-seed detail)"""
import collections, glob, json, os, sys
D = sys.argv[1]
VERB = len(sys.argv) > 2


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


tot = collections.Counter(); fa_kinds = collections.Counter(); miss_why = collections.Counter()
rec = collections.defaultdict(lambda: [0, 0, 0]); place_err = []; rep_rows = []
for f in sorted(glob.glob(os.path.join(D, "*.json"))):
    try:
        r = json.load(open(f))
    except Exception:
        continue
    if r.get("mode") != "night":
        tot["not night mode"] += 1
        continue
    tot["seeds"] += 1; tot["theft seeds"] += int(r["threats"] > 0); tot["men"] += r["threats"]; tot["valid"] += r["valid"]; tot["missed"] += r["missed"]; tot["fa"] += r["fa"]
    tot["landed"] += int(bool(r["landed"])); tot["cov_sum"] += r["coverage"]; tot["score_sum"] += r["score"]
    tot["max_h>22"] += int(r["max_h"] > 22.0)
    for v in r["verdicts"]:
        if v != "valid": fa_kinds[v] += 1
    got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    tf = {x["fid"]: x for x in r.get("tframes", [])}
    # per frame: detector recall on thieves inside, by box height; placement error of matched detections
    seen_good = collections.Counter(); found_good = collections.Counter(); why_last = {}
    for k, nf in enumerate(r.get("nframes", [])):
        t = tf.get(k + 1)
        if t is None:
            continue
        for lab in t["labs"]:
            if lab[0] != "thief":
                continue
            h = lab[5] - lab[3]
            m = max(((iou(lab[2:6], d[2:6]), d) for d in nf["dets"] if d[0] == 0), default=(0.0, None), key=lambda z: z[0])
            b = "<10" if h < 10 else "10-14" if h < 14 else "14-20" if h < 20 else "20-30" if h < 30 else "30-50" if h < 50 else ">=50"
            rec[b][0] += 1
            if m[0] >= 0.5:
                rec[b][1] += 1
                if m[1][1] >= 0.8: rec[b][2] += 1
                if lab[7] is not None:
                    place_err.append(((m[1][6] - lab[7][0]) ** 2 + (m[1][7] - lab[7][1]) ** 2) ** 0.5)
            if lab[6] and h >= 14:
                seen_good[lab[1]] += 1
                if m[0] >= 0.5 and m[1][1] >= 0.8: found_good[lab[1]] += 1
    line = []
    for k in sorted(r["stages"], key=int):
        k = int(k); st = r["stages"][str(k)]
        ins = sum(c for s2, c in st.items() if not s2.startswith("out:"))
        hr = (r.get("hear") or {}).get(str(k)) or {}
        fh = (hr.get("first_hear") or {})
        t_rep = next((q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"] and q["who"]["thief"] == k), None)
        if k in got:
            tot["reported before hearing"] += int(fh.get("t") is None or t_rep <= fh["t"])
        else:
            why = "never inside" if ins == 0 else "no good frame" if seen_good[k] == 0 else "net never sure" if found_good[k] == 0 else "found, not reported"
            miss_why[why] += 1
        line.append(f"man{k}:{'OK' if k in got else 'MISS'} rep {t_rep} hear {fh.get('t')} good {seen_good[k]}/{found_good[k]} {','.join(s2.split(':')[1] for s2 in st if s2.startswith('reaction'))}")
    bad = [(q["t"], q["verdict"], q["hit"]) for q in r["truth_reports"] if q["verdict"] != "valid"]
    if VERB or r["missed"] or r["fa"]:
        print(r["seed"][:10], "threats", r["threats"], "valid", r["valid"], "missed", r["missed"], "fa", r["fa"], "cov", round(r["coverage"], 3), "end", r["end"], "max_h", round(r["max_h"], 1),
              "act p99/max", r["act_ms_p99"], r["act_ms_max"], "|", " | ".join(line), "| bad:", bad, "| log:", [x for x in r.get("nlog", []) if x.get("what") != "report"][:6])
n = max(1, tot["seeds"])
print(f"{D}: night seeds {tot['seeds']} (theft {tot['theft seeds']}), men {tot['men']}: valid {tot['valid']} missed {tot['missed']} FA {tot['fa']} {dict(fa_kinds)}"
      f" | landed {tot['landed']} | mean coverage {tot['cov_sum'] / n:.4f} | mean score {tot['score_sum'] / n:.4f} | max_h>22: {tot['max_h>22']} | other mode {tot['not night mode']}")
print("  missed men:", dict(miss_why), "| valid reports made before the man heard the drone:", tot["reported before hearing"], "of", tot["valid"])
print("  detector on thieves by judge-box height (frames, found IoU>=.5, found with score>=.8):",
      {b: (v[0], f"{100 * v[1] / max(1, v[0]):.0f}%", f"{100 * v[2] / max(1, v[0]):.0f}%") for b, v in sorted(rec.items(), key=lambda z: ["<10", "10-14", "14-20", "20-30", "30-50", ">=50"].index(z[0]))})
if place_err:
    pe = sorted(place_err)
    print("  placement error of matched detections (m): median", round(pe[len(pe) // 2], 2), "p90", round(pe[9 * len(pe) // 10], 2), "p99", round(pe[99 * len(pe) // 100], 2), "n", len(pe))
