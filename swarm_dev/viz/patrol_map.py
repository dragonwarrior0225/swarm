"""Draw one logged patrol on the park map: fence, panel tables, planned sweep, the drone's flown path coloured by time,
thieves' paths, close-ups and reports. Writes a PNG and an animated GIF.
  /venv/main/bin/python viz/patrol_map.py LOG.json SITE.json OUT_PREFIX
LOG = a collect130+ result (timeline, reads, truth_reports); SITE = viz/site_dump.py output for the same seed."""
import sys, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
from matplotlib import patheffects as pe
from matplotlib.animation import FuncAnimation, PillowWriter

log, site = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
out = sys.argv[3]

INK, INK2, GRID = "#191919", "#666666", "#9c9c9c"
THIEF = ["#257de0", "#f47230", "#00b894"]          # categorical slots 1-3 (validated all-pairs)
DRONE = LinearSegmentedColormap.from_list("drone", ["#c8c8c8", "#191919"])   # one neutral hue, light -> dark = time
halo = [pe.withStroke(linewidth=3, foreground="white")]

T = np.array([row[0] for row in log["timeline"]])
D = np.array([row[1][:2] for row in log["timeline"]])
n_men = len(log["timeline"][0]) - 2
men = []
for k in range(n_men):
    pts = [(row[0], row[2 + k][0], row[2 + k][1], row[2 + k][3]) for row in log["timeline"] if row[2 + k] is not None]
    men.append(np.array(pts, dtype=float))
reported = {}
for q in log["truth_reports"]:
    if q["verdict"] == "valid" and q.get("who"):
        reported[q["who"]["thief"]] = (q["t"], q["who"]["xy"])
reads = [x for x in log["reads"] if x.get("xy")]
rep_reads = [x for x in reads if x.get("report")]
hear = {int(k): v["first_hear"] for k, v in log.get("hear", {}).items() if isinstance(v, dict) and v.get("first_hear")}
VERB = {"hide": "lay flat (hid)", "run": "ran", "freeze": "froze", "work": "worked on", None: "no reaction"}
ledger = [x.get("true") for x in sorted(rep_reads, key=lambda x: x["t"])]   # ledger man i = i-th report's true thief


def why_missed(k):
    mine = [x for x in reads if x.get("true") == k]
    held = [x for x in mine if isinstance(x.get("who"), int)]
    if held:
        j = ledger[held[-1]["who"]] if held[-1]["who"] < len(ledger) else None
        return f"taken for Thief {j + 1} at {held[-1]['t']:.0f} s" if isinstance(j, int) else "taken for a reported man"
    if not mine:
        return "never zoomed"
    return "close-ups never confirmed him"


def table_poly(cx, cy, length, width, heading):
    h = math.radians(heading)
    a, c = np.array([math.sin(h), math.cos(h)]), np.array([math.cos(h), -math.sin(h)])
    o = np.array([cx, cy])
    return [o + sa * a * length / 2 + sc * c * width / 2 for sa, sc in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def background(ax, planned=True):
    f = np.array(site["fence"])
    ax.add_patch(Polygon(f, closed=True, facecolor="#f4f4f2", edgecolor=INK2, linewidth=1.2, zorder=0))
    for r in site["tables"]:
        ax.add_patch(Polygon(table_poly(*r), closed=True, facecolor="#d4d4d4", edgecolor="none", zorder=1))
    for r in site["buildings"]:
        ax.add_patch(Polygon(table_poly(*r), closed=True, facecolor="#9c9c9c", edgecolor="none", zorder=1))
    if planned:
        for key, ls in (("first", (0, (4, 3))), ("second", (0, (1, 2.5)))):
            p = np.vstack([[0, 0], np.array(site[key])]) if key == "first" else np.array(site[key])
            ax.plot(p[:, 0], p[:, 1], color=GRID, lw=0.9, ls=ls, zorder=2)
    ax.plot(0, 0, marker="s", ms=9, color=INK, zorder=8)
    ax.annotate("Dock", (0, 0), xytext=(8, -4), textcoords="offset points", fontsize=9, color=INK, path_effects=halo, zorder=9)
    pad = 12
    ax.set_xlim(f[:, 0].min() - pad, f[:, 0].max() + pad)
    ax.set_ylim(f[:, 1].min() - pad, f[:, 1].max() + pad)
    ax.set_aspect("equal")
    ax.set_xlabel("east of dock (m)", color=INK2, fontsize=9)
    ax.set_ylabel("north of dock (m)", color=INK2, fontsize=9)
    ax.tick_params(colors=INK2, labelsize=8)
    for s in ax.spines.values():
        s.set_color("#d4d4d4")


# ------------------------------------------------------------------ static map
import os
fig, ax = plt.subplots(figsize=(10.5, 12.5), dpi=140)
background(ax, planned=os.environ.get("PLANNED", "1") == "1")
seg = np.stack([D[:-1], D[1:]], axis=1)
lc = LineCollection(seg, cmap=DRONE, linewidths=2.2, zorder=4, capstyle="round")
lc.set_array(T[:-1]); ax.add_collection(lc)
for i in range(15, len(D) - 1, 30):
    if np.hypot(*(D[i + 1] - D[i])) > 0.5:
        ax.annotate("", D[i + 1], D[i], arrowprops=dict(arrowstyle="-|>", color=DRONE(T[i] / T[-1]), lw=1.5, mutation_scale=13), zorder=5)
for t in range(60, int(T[-1]), 60):
    i = int(np.argmin(np.abs(T - t)))
    ax.plot(*D[i], marker="o", ms=4, color=DRONE(T[i] / T[-1]), zorder=6)
    ax.annotate(f"{t} s", D[i], xytext=(5, 5), textcoords="offset points", fontsize=8, color=INK2, path_effects=halo, zorder=9)
cx = np.array([x["xy"] for x in reads])
ax.scatter(cx[:, 0], cx[:, 1], s=22, facecolors="none", edgecolors=INK2, linewidths=0.8, zorder=5)
for x in rep_reads:
    ax.plot([x["drone"][0], x["xy"][0]], [x["drone"][1], x["xy"][1]], color=INK, lw=0.9, ls=(0, (2, 2)), zorder=6)
for k, M in enumerate(men):
    col = THIEF[k % 3]
    ax.plot(M[:, 1], M[:, 2], color=col, lw=2.0, zorder=7, solid_capstyle="round")
    ax.plot(M[0, 1], M[0, 2], marker="o", ms=7, mfc="white", mec=col, mew=2, zorder=8)
    if k in reported:
        t_r, xy = reported[k]
        ax.plot(*xy, marker="*", ms=17, color=col, mec="white", mew=1.2, zorder=9)
        label = f"Thief {k + 1}: reported at {t_r:.0f} s"
        at = xy
    else:
        inside = M[M[:, 3] > 0]
        last = inside[-1] if len(inside) else M[-1]
        ax.plot(last[1], last[2], marker="X", ms=12, color=col, mec="white", mew=1.2, zorder=9)
        label = f"Thief {k + 1}: MISSED\n   {why_missed(k)}"
        at = last[1:3]
    fh = hear.get(k)
    if fh:
        ax.plot(*fh["man"], marker="D", ms=8, mfc="white", mec=col, mew=1.8, zorder=9)
        label += (f"\n   heard the drone at {fh['t']:.0f} s, {fh['dist']:.0f} m away,"
                  f"\n   {'before any picture' if not fh.get('seen_before') else 'after being seen'}"
                  f" -> {VERB.get(fh.get('reaction'), fh.get('reaction'))}")
    # labels sit in a column in the empty lower-right corner (the park is the same diagonal strip in every seed)
    ax.annotate(label, at, xytext=(0.60, 0.30 - 0.095 * k), textcoords="axes fraction", fontsize=8.8, color=INK,
                path_effects=halo, zorder=10, va="top",
                arrowprops=dict(arrowstyle="-", color=col, lw=1, shrinkA=2, shrinkB=4))
cb = fig.colorbar(lc, ax=ax, fraction=0.025, pad=0.01)
cb.set_label("drone: time since start (s)", color=INK2, fontsize=9); cb.ax.tick_params(colors=INK2, labelsize=8)
cb.outline.set_edgecolor("#d4d4d4")
from matplotlib.lines import Line2D
handles = [Line2D([], [], color="#5a5a5a", lw=2.2, label="drone's flown path (light = early, dark = late)"),
           Line2D([], [], color=GRID, lw=0.9, ls=(0, (4, 3)), label="planned 1st sweep (lanes 25 m apart)"),
           Line2D([], [], color=GRID, lw=0.9, ls=(0, (1, 2.5)), label="planned 2nd sweep (across the 1st)"),
           Line2D([], [], color=INK2, marker="o", mfc="none", ls="none", ms=6, label=f"zoom close-up aimed here ({len(reads)})"),
           Line2D([], [], color=INK, lw=0.9, ls=(0, (2, 2)), label="report: drone -> man"),
           Line2D([], [], color=INK2, marker="o", mfc="white", ls="none", ms=7, mew=2, label="thief appears (outside fence)"),
           Line2D([], [], color=INK2, marker="*", ls="none", ms=13, label="reported (valid)"),
           Line2D([], [], color=INK2, marker="X", ls="none", ms=10, label="missed: last position inside"),
           Line2D([], [], color=INK2, marker="D", mfc="white", ls="none", ms=7, mew=1.8, label="where he first heard the drone"),
           Polygon([[0, 0]], facecolor="#d4d4d4", label="solar panel tables"),
           Polygon([[0, 0]], facecolor="#f4f4f2", edgecolor=INK2, label="inside the fence")]
for k in range(n_men):
    handles.append(Line2D([], [], color=THIEF[k % 3], lw=2, label=f"Thief {k + 1}'s path"))
ax.legend(handles=handles, loc="upper left", fontsize=8.5, frameon=True, framealpha=0.95, edgecolor="#d4d4d4")
when = "night" if log["night"] else "day"
ax.set_title(f"{os.environ.get('AGENT', 'v100')} patrol on the park map ({when} seed {str(log['seed'])[:8]}...)\n"
             f"{log['threats']} thieves: {log['valid']} reported, {log['missed']} missed, {log['fa']} false alarms; "
             f"flight {T[-1]:.0f} s, {log['end']}",
             loc="left", fontsize=12, color=INK)
fig.tight_layout()
fig.savefig(out + ".png", bbox_inches="tight", pad_inches=0.25)
print("wrote", out + ".png")

# ------------------------------------------------------------------ animation (every 2 s of the patrol)
fig2, ax2 = plt.subplots(figsize=(6.6, 8.4), dpi=90)
background(ax2, planned=False)
trail = LineCollection([], cmap=DRONE, linewidths=2.0, zorder=4); trail.set_clim(0, T[-1]); ax2.add_collection(trail)
drone_dot, = ax2.plot([], [], marker="^", ms=11, color=INK, zorder=9)
man_dots = [ax2.plot([], [], marker="o", ms=8, color=THIEF[k % 3], mec="white", mew=1, zorder=8)[0] for k in range(n_men)]
man_trails = [ax2.plot([], [], color=THIEF[k % 3], lw=1.5, alpha=0.8, zorder=7)[0] for k in range(n_men)]
clock = ax2.text(0.01, 0.98, "", transform=ax2.transAxes, va="top", fontsize=12, color=INK, path_effects=halo)
events = ax2.text(0.01, 0.93, "", transform=ax2.transAxes, va="top", fontsize=10, color=INK, path_effects=halo)
ax2.text(0.01, 0.01, "\u25b2 drone (grey trail: light = early)   \u25cf thieves   \u2605 reported   \u25cb close-up aimed",
         transform=ax2.transAxes, fontsize=8, color=INK2, path_effects=halo)
zoom_sc = ax2.scatter([], [], s=24, facecolors="none", edgecolors=INK2, linewidths=0.8, zorder=5)
star = [None] * n_men
frames = list(range(0, len(T), 2))


def draw(i):
    t = T[i]
    trail.set_segments(seg[:max(0, i)]); trail.set_array(T[:max(0, i)])
    drone_dot.set_data([D[i, 0]], [D[i, 1]])
    msg = []
    for k, M in enumerate(men):
        sel = M[M[:, 0] <= t]
        if len(sel):
            man_dots[k].set_data([sel[-1, 1]], [sel[-1, 2]])
            man_trails[k].set_data(sel[:, 1], sel[:, 2])
        if k in reported and reported[k][0] <= t:
            if star[k] is None:
                star[k] = ax2.plot(*reported[k][1], marker="*", ms=18, color=THIEF[k % 3], mec="white", mew=1.2, zorder=10)[0]
            msg.append((reported[k][0], f"Thief {k + 1} reported at {reported[k][0]:.0f} s"))
        fh = hear.get(k)
        if fh and fh["t"] <= t:
            msg.append((fh["t"], f"Thief {k + 1} heard the drone at {fh['t']:.0f} s -> {VERB.get(fh.get('reaction'), fh.get('reaction'))}"))
    z = [x["xy"] for x in reads if x["t"] <= t]
    zoom_sc.set_offsets(np.array(z) if z else np.zeros((0, 2)))
    clock.set_text(f"t = {t:.0f} s    close-ups so far: {len(z)}")
    events.set_text("\n".join(m for _, m in sorted(msg)))
    return []


fig2.tight_layout()
anim = FuncAnimation(fig2, draw, frames=frames, interval=80)
anim.save(out + ".gif", writer=PillowWriter(fps=12))
print("wrote", out + ".gif")
