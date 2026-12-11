"""Summaries of dbg/nz_trace.py outputs: per man, the seconds a wide frame showed him (by feed, box height), before and
after he first heard the drone, the agent's tracks near him then (zooms, dead), and how he left.  python c40/nz_sum.py FILES"""
import sys, re, ast, collections
for fn in sys.argv[1:]:
    lines = [l for l in open(fn) if l.startswith("t ")]
    if not lines: print(fn.split("/")[-1], "NO DATA"); continue
    heard = None; shown = []; trk = []; out_t = None; stages = collections.Counter(); first_in = None
    for l in lines:
        m = re.match(r"t\s+([\d.]+)\s+(IN |out)\s+(.{14})\s+(.{10})\s+hears (\d) d\s+([\d.]+) h\s+[\d.]+ feed (\w+) hpx (\S+) \|.*\| tracks (.*)$", l.strip())
        if not m: continue
        t, ins, stage, react, hears, d, feed, hpx, tracks = m.groups()
        t = float(t); d = float(d)
        if ins.strip() == "IN" and first_in is None: first_in = t
        if ins.strip() == "out" and first_in is not None and out_t is None: out_t = t
        stages[stage.strip()[:12]] += 1
        if hears == "1" and heard is None: heard = (t, d)
        if hpx != "None":
            shown.append((t, feed, float(hpx), d, heard is None))
        try:
            tl = ast.literal_eval(tracks)
        except Exception:
            tl = []
        for q in tl:
            trk.append((t, q[0], q[1], q[3], q[4], q[5]))
    before = [s for s in shown if s[4]]; after = [s for s in shown if not s[4]]
    tids = sorted({q[1] for q in trk})
    tinfo = {}
    for q in trk:
        tinfo[q[1]] = (q[4], q[5], max(tinfo.get(q[1], (0, "", 0))[2], q[3]))
    print(fn.split("/")[-1].replace(".txt", ""), "| in at", first_in, "| heard", heard, "| left fence", out_t,
          "| frames showing him before hearing:", len(before), [(s[0], s[1][:3], s[2], round(s[3])) for s in before[:4]],
          "| after:", len(after), [(s[0], s[1][:3], s[2]) for s in after[:3]],
          "| tracks near him:", {k: tinfo[k] for k in tids[:5]})
