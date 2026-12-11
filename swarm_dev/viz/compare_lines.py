"""Side-by-side maps of the moving line by day, on a dark night as v100 flies it, and on a dark night as v215 flies it.
  /venv/main/bin/python viz/compare_lines.py OUT.png
Inputs are fixed below (logs with a per-second timeline: collect130/150 for the legacy patrol, collect202 for the night patrol)."""
import sys, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Circle
from matplotlib.lines import Line2D
from matplotlib import patheffects as pe

out = sys.argv[1]
R = "/root/swarm_dev/"
DAY, DARK = "130482005334046193094880742957811385613", "6542126192639236695229274203378445601"
PANELS = [
    dict(title="DAY  (v100 and v215 fly the same)", sub="lanes 25 m apart, flown twice", log=R + f"c40/fn_v100/{DAY}.json", site=R + "viz/site_130482.json", kind="lanes"),
    dict(title="DARK NIGHT, as v100 flies it", sub="the same lanes as by day", log=R + f"c40/viz_v100/{DARK}.json", site=R + f"viz/site_{DARK}.json", kind="lanes"),
    dict(title="DARK NIGHT, as v215 flies it", sub="stand off, watch, then one loop", log=R + f"c40/t214_gate/{DARK}.json", site=R + f"viz/site_{DARK}.json", kind="standoff"),
]
INK, INK2, GRID = "#191919", "#666666", "#9c9c9c"
THIEF = ["#257de0", "#f47230", "#00b894"]
DRONE = LinearSegmentedColormap.from_list("drone", ["#cfcfcf", "#191919"])
halo = [pe.withStroke(linewidth=3, foreground="white")]


def tpoly(cx, cy, L, W, hd):
    h = math.radians(hd); a = np.array([math.sin(h), math.cos(h)]); c = np.array([math.cos(h), -math.sin(h)]); o = np.array([cx, cy])
    return [o + sa * a * L / 2 + sc * c * W / 2 for sa, sc in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


fig, axes = plt.subplots(1, 3, figsize=(18.5, 9.6), dpi=120)
lc = None
for ax, P in zip(axes, PANELS):
    log, site = json.load(open(P["log"])), json.load(open(P["site"]))
    f = np.array(site["fence"])
    ax.add_patch(Polygon(f, closed=True, facecolor="#f4f4f2", edgecolor=INK2, lw=1.1, zorder=0))
    for t_ in site["tables"]:
        ax.add_patch(Polygon(tpoly(*t_), closed=True, facecolor="#d9d9d9", edgecolor="none", zorder=1))
    tl = log["timeline"]
    T = np.array([r[0] for r in tl]); D = np.array([r[1][:2] for r in tl])
    seg = np.stack([D[:-1], D[1:]], axis=1)
    lc = LineCollection(seg, cmap=DRONE, linewidths=2.4, zorder=4, capstyle="round"); lc.set_array(T[:-1]); lc.set_clim(0, 390); ax.add_collection(lc)
    for i in range(12, len(D) - 1, 26):
        if np.hypot(*(D[i + 1] - D[i])) > 0.8:
            ax.annotate("", D[i + 1], D[i], arrowprops=dict(arrowstyle="-|>", color=DRONE(T[i] / 390), lw=1.4, mutation_scale=12), zorder=5)
    marks = range(60, int(T[-1]), 60)
    for tt in marks:
        i = int(np.argmin(np.abs(T - tt)))
        if P["kind"] == "standoff" and np.hypot(*(D[i] - D[max(0, i - 20)])) < 2.0:
            continue                                   # standing still: the phase labels say when
        ax.plot(*D[i], "o", ms=3.5, color=DRONE(tt / 390), zorder=6)
        ax.annotate(f"{tt} s", D[i], xytext=(5, 4), textcoords="offset points", fontsize=8.5, color=INK2, path_effects=halo, zorder=9)
    ax.plot(0, 0, "s", ms=9, color=INK, zorder=8)
    ax.annotate("Dock", (0, 0), xytext=(8, 6), textcoords="offset points", fontsize=9.5, color=INK, path_effects=halo, zorder=9)
    # thieves
    n_men = len(tl[0]) - 2
    rep = {q["who"]["thief"]: q for q in log["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    lines = []
    for k in range(n_men):
        M = np.array([(r[0], r[2 + k][0], r[2 + k][1], r[2 + k][3]) for r in tl if r[2 + k] is not None], float)
        if not len(M):
            continue
        col = THIEF[k % 3]
        ax.plot(M[:, 1], M[:, 2], color=col, lw=1.8, zorder=7)
        ax.plot(M[0, 1], M[0, 2], "o", ms=6, mfc="white", mec=col, mew=1.8, zorder=8)
        if k in rep:
            ax.plot(*rep[k]["who"]["xy"], marker="*", ms=17, color=col, mec="white", mew=1.1, zorder=10)
            lines.append((col, f"Thief {k + 1}: reported at {rep[k]['t']:.0f} s"))
        else:
            ins = M[M[:, 3] > 0]; last = ins[-1] if len(ins) else M[-1]
            ax.plot(last[1], last[2], marker="X", ms=12, color=col, mec="white", mew=1.1, zorder=10)
            lines.append((col, f"Thief {k + 1}: MISSED"))
    # the stand-off patrol's phases
    if P["kind"] == "standoff":
        nl = log.get("nlog") or []
        hole = next((e for e in nl if e["what"] == "hole"), None)
        ret = next((e for e in nl if e["what"] == "retreat"), None)
        loop_t = next((x["t"] for x in log["nframes"] if x["stage"] == "loop"), None)
        home_t = next((x["t"] for x in log["nframes"] if x["stage"] == "home"), None)
        ax.add_patch(Circle((0, 0), 9, facecolor="none", edgecolor=INK, lw=1.2, ls=(0, (2, 2)), zorder=6))
        box = dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#d4d4d4", lw=0.8)
        ax.annotate(f"1  Hover over the dock, turning;\n    the thermal camera scans\n    (take-off to {hole['t']:.0f} s)" if hole else "1  Hover over the dock, turning (to 228 s)",
                    (-6, 6), xytext=(0.03, 0.965), textcoords="axes fraction", va="top", fontsize=9.5, color=INK, bbox=box, zorder=11,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
        if hole and ret:
            H, S = np.array(hole["xy"]), np.array(ret["to"])
            ax.plot(*S, marker="D", ms=9, mfc="white", mec=INK, mew=1.6, zorder=9)
            ax.plot([S[0], H[0]], [S[1], H[1]], color=INK, lw=1.0, ls=(0, (3, 3)), zorder=6)
            ax.plot(*H, marker="o", ms=13, mfc="none", mec=INK, mew=1.4, zorder=9)
            ax.annotate(f"2  Crew seen at the fence at {hole['t']:.0f} s:\n    move to a watching point\n    {np.hypot(*(S - H)):.0f} m away, out of earshot;\n    report each man as he\n    steps in; stay to {loop_t:.0f} s",
                        S, xytext=(0.03, 0.80), textcoords="axes fraction", va="top", fontsize=9.5, color=INK, bbox=box, zorder=11,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
            ax.annotate("their way in", H, xytext=(-62, 14), textcoords="offset points", fontsize=9, color=INK2, path_effects=halo, zorder=11)
        if loop_t:
            i = int(np.argmin(np.abs(T - (loop_t + 62))))
            ax.annotate(f"3  One loop round the park,\n    {loop_t:.0f}-{home_t:.0f} s, then home", D[i], xytext=(0.52, 0.30), textcoords="axes fraction", va="top", fontsize=9.5, color=INK,
                        bbox=box, zorder=11, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    y0 = 0.16
    for j, (col, txt) in enumerate(lines):
        ax.plot([0.60], [y0 - 0.032 * j], marker="s", ms=8, color=col, transform=ax.transAxes, clip_on=False, zorder=12)
        ax.text(0.625, y0 - 0.032 * j, txt, transform=ax.transAxes, va="center", fontsize=10, color=INK, path_effects=halo, zorder=12)
    pad = 10
    ax.set_xlim(f[:, 0].min() - pad, f[:, 0].max() + pad); ax.set_ylim(f[:, 1].min() - pad, f[:, 1].max() + pad); ax.set_aspect("equal")
    ax.set_title(f"{P['title']}\n{P['sub']}", loc="left", fontsize=11.5, color=INK)
    ax.text(0.60, y0 - 0.032 * len(lines) - 0.004, f"{log['valid']} of {log['threats']} reported, {log['fa']} false alarms,\nlanded at {T[-1]:.0f} s",
            transform=ax.transAxes, va="top", fontsize=9.5, color=INK2, path_effects=halo, zorder=12)
    ax.tick_params(labelsize=8, colors=INK2)
    ax.set_xlabel("east of dock (m)", fontsize=9, color=INK2)
    for sp in ax.spines.values():
        sp.set_color("#d4d4d4")
axes[0].set_ylabel("north of dock (m)", fontsize=9, color=INK2)
handles = [Line2D([], [], color="#5a5a5a", lw=2.4, label="drone's path (light = early, dark = late)"),
           Line2D([], [], color=INK2, marker="o", mfc="white", ls="none", ms=6, mew=1.8, label="thief first appears (outside the fence)"),
           Line2D([], [], color=INK2, lw=1.8, label="thief's path (one colour per thief)"),
           Line2D([], [], color=INK2, marker="*", ls="none", ms=13, label="reported"),
           Line2D([], [], color=INK2, marker="X", ls="none", ms=10, label="missed (last place inside)"),
           Polygon([[0, 0]], facecolor="#d9d9d9", label="solar panel tables")]
fig.legend(handles=handles, loc="lower center", ncol=6, fontsize=9.5, frameon=False, bbox_to_anchor=(0.47, 0.035))
fig.subplots_adjust(left=0.045, right=0.93, top=0.86, bottom=0.12, wspace=0.10)
cb = fig.colorbar(lc, cax=fig.add_axes([0.945, 0.25, 0.008, 0.5]))
cb.set_label("time since the start of the patrol (s)", fontsize=9, color=INK2); cb.ax.tick_params(labelsize=8, colors=INK2); cb.outline.set_edgecolor("#d4d4d4")
fig.suptitle("The drone's moving line: by day, and on a dark night before and after the change", x=0.045, y=0.965, ha="left", fontsize=14, color=INK)
fig.savefig(out, bbox_inches="tight", pad_inches=0.25)
print("wrote", out)
