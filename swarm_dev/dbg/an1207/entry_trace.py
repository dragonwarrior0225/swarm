"""Frame-by-frame trace of a crew stepping in (development): per thermal frame, each man's judge box (height px, I = inside)
and the detection on him (score, track, rule that kept the report back).   python3 dbg/an1207/entry_trace.py DIR SEED [T0 T1]"""
import json, sys, os
os.chdir("/root/swarm_dev")
d, s = sys.argv[1], sys.argv[2]
r = json.load(open(f"c40/{d}/{s}.json"))
def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    q = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - q
    return q / u if u > 0 else 0.0
n = int(r["threats"])
tl = r["timeline"]
t_in = []
for k in range(n):
    t_in.append(next((row[0] for row in tl if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]), None))
valid = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
print("seed", s, "| crew", n, "| stepped in at", t_in, "| valid reports", valid, "| other verdicts", [(q["t"], q["verdict"]) for q in r["truth_reports"] if q["verdict"] != "valid"])
print("stages", {k: {a: b for a, b in v.items()} for k, v in r["stages"].items()})
for e in r["nlog"]:
    if e["what"] in ("hole", "retreat", "stay", "report", "hole done", "again"):
        print("  log", {k: v for k, v in e.items() if k not in ("box",)})
ts = [t for t in t_in if t is not None]
t0 = float(sys.argv[3]) if len(sys.argv) > 3 else min(ts) - 4
t1 = float(sys.argv[4]) if len(sys.argv) > 4 else max(ts) + 24
nf = {x["t"]: x for x in r["nframes"]}
for fr in r["tframes"]:
    if not t0 <= fr["t"] <= t1:
        continue
    a = nf.get(fr["t"])
    cells = []
    used = set()
    for k in range(n):
        lab = next((l for l in fr["labs"] if l[0] == "thief" and l[1] == k), None)
        if lab is None:
            cells.append(f"{'-':30s}")
            continue
        det = None
        if a:
            best = max(enumerate(a["dets"]), key=lambda q: iou(q[1][2:6], lab[2:6]), default=None)
            if best is not None and iou(best[1][2:6], lab[2:6]) >= 0.3:
                det = best[1]; used.add(best[0])
        txt = f"{lab[5] - lab[3]:4.0f}px{'I' if lab[6] else 'o'} x{(lab[2] + lab[4]) / 2:4.0f}"
        if det is not None:
            txt += f" {'D' if det[0] == 1 else 'p'}{det[1]:.2f} t{det[9]:<3d} {str(det[11] or 'OK')[:6]:6s}"
        cells.append(f"{txt:30s}")
    extra = ""
    if a:
        ex = [q for i, q in enumerate(a["dets"]) if i not in used]
        if ex:
            extra = " +" + " ".join(f"{'D' if q[0] == 1 else 'p'}{q[1]:.2f}@x{(q[2] + q[4]) / 2:.0f},h{q[5] - q[3]:.0f},t{q[9]},{str(q[11] or 'OK')[:5]}" for q in ex[:3])
    print(f"{fr['t']:6.1f} {('r%.0f' % (a['dets'][0][8]) if a and a['dets'] else ''):5s} | " + " | ".join(cells) + extra)
