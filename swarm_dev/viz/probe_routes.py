"""Side-by-side maps of probe flights (dbg/collect_probe_r.py outputs) over the park. Dev tool.
  /venv/main/bin/python viz/probe_routes.py SITE.json OUT.png TITLE1=PROBE1.json [TITLE2=PROBE2.json ...]"""
import sys, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
from matplotlib import patheffects as pe
site = json.load(open(sys.argv[1])); out = sys.argv[2]
runs = [(a.split("=", 1)[0], json.load(open(a.split("=", 1)[1]))) for a in sys.argv[3:]]
INK, INK2 = "#191919", "#666666"
DRONE = LinearSegmentedColormap.from_list("drone", ["#c8c8c8", "#191919"])
halo = [pe.withStroke(linewidth=3, foreground="white")]
def tpoly(cx, cy, L, W, hd):
    h = math.radians(hd); a = np.array([math.sin(h), math.cos(h)]); c = np.array([math.cos(h), -math.sin(h)]); o = np.array([cx, cy])
    return [o + sa * a * L / 2 + sc * c * W / 2 for sa, sc in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
fig, axes = plt.subplots(1, len(runs), figsize=(5.6 * len(runs), 7.6), dpi=130, squeeze=False)
f = np.array(site["fence"])
for ax, (title, r) in zip(axes[0], runs):
    ax.add_patch(Polygon(f, closed=True, facecolor="#f4f4f2", edgecolor=INK2, lw=1.1))
    for t in site["tables"]:
        ax.add_patch(Polygon(tpoly(*t), closed=True, facecolor="#d4d4d4", edgecolor="none"))
    d = np.array([[q[0], q[1], q[2]] for q in r["drone"]])
    fl = d[(d[:, 0] >= (r["t_fly"] or 0))]
    seg = np.stack([fl[:-1, 1:3], fl[1:, 1:3]], axis=1)
    lc = LineCollection(seg, cmap=DRONE, linewidths=2.0); lc.set_array(fl[:-1, 0]); lc.set_clim(0, 390); ax.add_collection(lc)
    for i in range(10, len(fl) - 1, 12):
        if np.hypot(*(fl[i + 1, 1:3] - fl[i, 1:3])) > 1:
            ax.annotate("", fl[i + 1, 1:3], fl[i, 1:3], arrowprops=dict(arrowstyle="-|>", color=DRONE(fl[i, 0] / 390), lw=1.3, mutation_scale=11))
    for tt in range(60, int(fl[-1, 0]), 60):
        i = int(np.argmin(np.abs(fl[:, 0] - tt)))
        ax.annotate(f"{tt} s", fl[i, 1:3], xytext=(4, 4), textcoords="offset points", fontsize=7.5, color=INK2, path_effects=halo)
    ax.plot(0, 0, "s", color=INK, ms=7)
    ax.set_xlim(f[:, 0].min() - 8, f[:, 0].max() + 8); ax.set_ylim(f[:, 1].min() - 8, f[:, 1].max() + 8); ax.set_aspect("equal")
    ax.set_title(f"{title}\nroute {r['route_m']:.0f} m, home pressed at {r['t_home']:.0f} s", fontsize=10, color=INK, loc="left")
    ax.tick_params(labelsize=7, colors=INK2)
fig.tight_layout(); fig.savefig(out, bbox_inches="tight"); print("wrote", out)
