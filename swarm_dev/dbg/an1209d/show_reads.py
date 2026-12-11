"""Timeline of a day flight's close-ups with truth: python3 dbg/an1209d/show_reads.py SEEDPREFIX DIR [DIR...]"""
import json, glob, sys, os
pre, dirs = sys.argv[1], sys.argv[2:]
for d in dirs:
    fs = glob.glob(os.path.join(d, pre + "*.json"))
    if fs: break
j = json.load(open(fs[0]))
print("seed", j["seed"], "crew", j["threats"], "valid", j.get("valid_reports"), "FA", j.get("false_alarms"), "cov", j.get("coverage"))
for m, st in sorted(j["stages"].items()):
    print("  man", m, {k: round(v, 1) for k, v in st.items()})
k = 0
for r in j["reads"]:
    c = ""
    for x in r.get("cands") or []:
        c += f" [M{x[0]} d{x[1]} dist{x[2]} dt{x[3]} ap{int(x[7])} gap{x[9]}" + (f" p{x[12]}" if len(x) > 12 else "") + "]"
    v = ""
    if r.get("report"):
        t = j["truth_reports"][k]; k += 1
        v = f" REPORT->{t['verdict']}" + (f"(thief {t['who'].get('thief')})" if t.get("who") else "")
    tk = " trk:" + ",".join(f"T{t[0]}{'=M%d' % t[2] if t[2] is not None else ''}@{t[7]}s/ap{t[4]}" for t in r.get("trk") or [])
    flags = "".join(f" {f}" for f in ("unsure", "deferred", "partial", "gather", "fused", "watch", "lg", "w", "refined") if r.get(f))
    print(f"t{r.get('t')} T{r.get('track')} xy{r.get('xy')} true={r.get('true')} in={r.get('inside')} iou={r.get('iou')} p={r.get('p')} z#{r.get('zooms')} "
          f"who={r.get('who')} why={r.get('why')} ps={r.get('p_same')}{flags}{v}{c}{tk}")
