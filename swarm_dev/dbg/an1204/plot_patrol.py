"""Plot a logged patrol: drone path (colour = time), each man's path while inside (thick) / outside (thin), reports.
  python plot_patrol.py LOG_JSON OUT_PNG"""
import json, sys, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
r = json.load(open(sys.argv[1]))
tl = r["timeline"]
P = np.array([row[1][:2] for row in tl]); T = np.array([row[0] for row in tl])
fig, ax = plt.subplots(1, 2, figsize=(19, 9))
for a, (t0, t1) in zip(ax, ((0, 200), (200, 400))):
    m = (T >= t0) & (T < t1)
    a.plot(P[:, 0], P[:, 1], color="0.85", lw=0.8)
    sc = a.scatter(P[m, 0], P[m, 1], c=T[m], s=6, cmap="viridis")
    for i in np.flatnonzero(m)[::20]:
        a.text(P[i, 0], P[i, 1], f"{T[i]:.0f}", fontsize=6, color="0.3")
    nmen = max(len(row) - 2 for row in tl)
    cols = ["r", "m", "orange", "brown", "c"]
    for k in range(nmen):
        pts = [(row[0], row[2 + k]) for row in tl if len(row) > 2 + k and row[2 + k] is not None]
        ins = np.array([[p[0], p[1]] for t, p in pts if p[3] and t0 <= t < t1]); out = np.array([[p[0], p[1]] for t, p in pts if not p[3] and t0 <= t < t1])
        if len(out): a.plot(out[:, 0], out[:, 1], ".", color=cols[k % 5], ms=2, alpha=0.4)
        if len(ins):
            a.plot(ins[:, 0], ins[:, 1], "o", color=cols[k % 5], ms=4, label=f"man {k} inside {min(t for t, p in pts if p[3]):.0f}-{max(t for t, p in pts if p[3]):.0f} s")
            a.text(ins[0, 0], ins[0, 1], f" {k}", color=cols[k % 5], fontsize=11)
    for q in r["truth_reports"]:
        if t0 <= q["t"] < t1:
            a.plot(q["drone"][0], q["drone"][1], "k*" if q["verdict"] == "valid" else "rx", ms=11)
            a.text(q["drone"][0], q["drone"][1], f" {q['verdict'][:3]} {q['t']:.0f}", fontsize=7)
    a.plot(0, 0, "ks", ms=8); a.set_aspect("equal"); a.set_title(f"t {t0}-{t1} s"); a.legend(fontsize=7, loc="best"); a.grid(alpha=0.3)
fig.suptitle(f"seed {str(r['seed'])[:10]} threats {r['threats']} missed {r['missed']} fa {r['fa']} verdicts {r['verdicts']}")
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=70)
