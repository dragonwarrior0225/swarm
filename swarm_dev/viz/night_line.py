"""The night moving line of the stand-off patrol as the live zip flies it (v228): three logged nights side by side
(nobody comes / one thief / a crew of three), plus one animated GIF per night.
  /venv/main/bin/python viz/night_line.py OUT_PREFIX                     the three-night map (PNG)
  /venv/main/bin/python viz/night_line.py OUT_PREFIX gif [empty|lone|crew]   the animations only (one frame a second)
  /venv/main/bin/python viz/night_line.py OUT_PREFIX frames [KEY]           a few still frames of each animation, to check
Inputs are fixed below: collect202 logs (nframes = drone pose every 0.5 s, nlog = patrol events, timeline = the thieves
each second) and the site maps made by viz/site_dump.py SEED viz/site_SEED.json."""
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
from matplotlib.animation import FuncAnimation, PillowWriter

out = sys.argv[1]
MODE = sys.argv[2] if len(sys.argv) > 2 else "map"
ONLY = sys.argv[3] if len(sys.argv) > 3 else None
R = "/root/swarm_dev/"
EMPTY, LONE, CREW = "99359029510229634561101274467724335708", "117700609354201196995342406071838352825", "230435639654695543261532580947027601392"
PANELS = [
    dict(key="empty", title="NOBODY COMES", log=R + f"c40/k228_e/{EMPTY}.json", site=R + f"viz/site_{EMPTY}.json"),
    dict(key="lone", title="ONE THIEF", log=R + f"c40/k228_t/{LONE}.json", site=R + f"viz/site_{LONE}.json"),
    dict(key="crew", title="A CREW OF THREE", log=R + f"c40/k228_t/{CREW}.json", site=R + f"viz/site_{CREW}.json"),
]
INK, INK2, GRID = "#191919", "#666666", "#9c9c9c"
THIEF = ["#257de0", "#f47230", "#00b894"]                    # categorical slots 1-3 (validated all-pairs)
DRONE = LinearSegmentedColormap.from_list("drone", ["#c6c6c6", "#191919"])   # one neutral hue, light -> dark = time
T_MAX = 380.0
HALF_H = math.degrees(math.atan(math.tan(math.radians(22.5)) * 640 / math.hypot(640, 512)))   # thermal camera, half width
HALF_V = math.degrees(math.atan(math.tan(math.radians(22.5)) * 512 / math.hypot(640, 512)))   # ... half height
SEE_M = 120.0                                                # the view is drawn out to here
halo = [pe.withStroke(linewidth=3, foreground="white")]
PHASE = {1: "Hover over the dock, turning:\nthe thermal camera sweeps the park",
         2: "Stand off: move to a watching point {d:.0f} m from\nthe way in, report each man as he steps inside",
         3: "One loop round the park, nose swinging,\nlooking far ahead",
         4: "Mop-up: look at the patches not searched yet",
         5: "Fly home and land"}
SHORT = {1: "hover over the dock, turning", 2: "stand off and watch the way in", 3: "one loop round the park", 4: "mop-up", 5: "home"}


def tpoly(cx, cy, L, W, hd):
    h = math.radians(hd); a = np.array([math.sin(h), math.cos(h)]); c = np.array([math.cos(h), -math.sin(h)]); o = np.array([cx, cy])
    return [o + sa * a * L / 2 + sc * c * W / 2 for sa, sc in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def prep(P):
    log, site = json.load(open(P["log"])), json.load(open(P["site"]))
    nf = log["nframes"]
    T = np.array([0.0] + [x["t"] for x in nf]); D = np.array([[0.0, 0.0]] + [x["eye"][:2] for x in nf])
    first = lambda st: next((x["t"] for x in nf if x["stage"] == st), None)
    t_loop, t_mop, t_home = first("loop"), first("mop"), first("home")
    nl = log.get("nlog") or []
    hole = next((e for e in nl if e["what"] == "hole"), None)
    ret = next((e for e in nl if e["what"] == "retreat"), None)
    ph = [(1, 0.0, ret["t"] if ret else t_loop)]
    if ret:
        ph.append((2, ret["t"], t_loop))
    ph.append((3, t_loop, t_mop if t_mop is not None else t_home))
    if t_mop is not None and t_home - t_mop >= 2.0:
        ph.append((4, t_mop, t_home))
    ph.append((5, t_home, float(T[-1])))
    tl = log["timeline"]
    men = []
    for k in range((len(tl[0]) - 2) if tl else 0):
        M = np.array([(r[0], r[2 + k][0], r[2 + k][1], r[2 + k][3]) for r in tl if r[2 + k] is not None], float)
        if len(M):
            men.append((k, M))
    rep = {q["who"]["thief"]: q for q in log["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    hear = {int(k): v["first_hear"] for k, v in (log.get("hear") or {}).items() if isinstance(v, dict) and v.get("first_hear")}
    return dict(P, log=log, site=site, nf=nf, T=T, D=D, ph=ph, hole=hole, ret=ret, men=men, rep=rep, hear=hear,
                seg=np.stack([D[:-1], D[1:]], axis=1))


def background(ax, Q):
    f = np.array(Q["site"]["fence"])
    ax.add_patch(Polygon(f, closed=True, facecolor="#f4f4f2", edgecolor=INK2, lw=1.1, zorder=0))
    for t_ in Q["site"]["tables"]:
        ax.add_patch(Polygon(tpoly(*t_), closed=True, facecolor="#d9d9d9", edgecolor="none", zorder=1))
    for t_ in Q["site"]["buildings"]:
        ax.add_patch(Polygon(tpoly(*t_), closed=True, facecolor="#9c9c9c", edgecolor="none", zorder=1))
    ax.plot(0, 0, "s", ms=9, color=INK, zorder=8)
    pad = 10
    ax.set_xlim(f[:, 0].min() - pad, f[:, 0].max() + pad); ax.set_ylim(f[:, 1].min() - pad, f[:, 1].max() + pad); ax.set_aspect("equal")
    ax.tick_params(labelsize=8, colors=INK2)
    ax.set_xlabel("east of dock (m)", fontsize=9, color=INK2)
    for sp in ax.spines.values():
        sp.set_color("#d4d4d4")


def badge(ax, n, xy, off, z=12):
    ax.annotate(str(n), xy, xytext=off, textcoords="offset points", ha="center", va="center", fontsize=10, fontweight="bold", color=INK,
                bbox=dict(boxstyle="circle,pad=0.22", facecolor="white", edgecolor=INK, lw=1.2), zorder=z,
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.8, shrinkA=0, shrinkB=2))


def strip(ax, Q, stars=True):
    """The patrol's clock: the same light-to-dark shade as the line on the map, cut into the numbered phases."""
    end = float(Q["T"][-1])
    ax.imshow(np.linspace(0, end / T_MAX, 256)[None, :], extent=(0, end, 0, 1), aspect="auto", cmap=DRONE, vmin=0, vmax=1, zorder=1)
    for n, a, b in Q["ph"]:
        if a > 0:
            ax.plot([a, a], [-0.08, 1.08], color="white", lw=2.5, zorder=3, solid_capstyle="butt")
        ax.text((a + b) / 2, 1.62, str(n), ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK, zorder=5,
                bbox=dict(boxstyle="circle,pad=0.2", facecolor="white", edgecolor=INK, lw=1.1))
    if stars:
        for k, q in Q["rep"].items():
            ax.plot(q["t"], 0.5, marker="*", ms=14, color=THIEF[k % 3], mec="white", mew=1.0, zorder=6)
    ax.set_xlim(0, T_MAX); ax.set_ylim(-0.1, 2.3); ax.set_yticks([])
    ax.set_xticks(range(0, 361, 60)); ax.tick_params(labelsize=8, colors=INK2, length=3)
    ax.set_xlabel("seconds since the start of the patrol", fontsize=9, color=INK2)
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#d4d4d4")


def at(Q, t):
    return Q["D"][int(np.argmin(np.abs(Q["T"] - t)))]


Qs = [prep(P) for P in PANELS]

# ------------------------------------------------------------------ static figure: three nights
BADGE_OFF = {"empty": {1: (-24, 20), 3: (24, 14), 4: (26, 4), 5: (-24, -6)},
             "lone": {1: (-24, 20), 2: (-26, 8), 3: (24, 14), 4: (26, 4), 5: (34, 20)},
             "crew": {1: (-24, 20), 2: (-26, 8), 3: (24, 14), 5: (26, 0)}}
fig = plt.figure(figsize=(19.0, 13.2), dpi=120 if MODE == "map" else 20)
gs = fig.add_gridspec(3, 3, height_ratios=[1.0, 0.055, 0.17], hspace=0.16, wspace=0.10, left=0.045, right=0.985, top=0.895, bottom=0.075)
for j, Q in enumerate(Qs):
    ax = fig.add_subplot(gs[0, j]); background(ax, Q)
    T, D, log = Q["T"], Q["D"], Q["log"]
    lc = LineCollection(Q["seg"], cmap=DRONE, linewidths=2.4, zorder=4, capstyle="round"); lc.set_array(T[:-1]); lc.set_clim(0, T_MAX); ax.add_collection(lc)
    for i in range(30, len(D) - 4, 44):
        if np.hypot(*(D[i + 4] - D[i])) > 3.0:
            ax.annotate("", D[i + 2], D[i], arrowprops=dict(arrowstyle="-|>", color=DRONE(T[i] / T_MAX), lw=1.4, mutation_scale=12), zorder=5)
    ax.add_patch(Circle((0, 0), 9, facecolor="none", edgecolor=INK, lw=1.2, ls=(0, (2, 2)), zorder=6))
    ax.annotate("Dock", (0, 0), xytext=(9, -12), textcoords="offset points", fontsize=9.5, color=INK, path_effects=halo, zorder=9)
    lines = []
    for k, M in Q["men"]:
        col = THIEF[k % 3]
        ax.plot(M[:, 1], M[:, 2], color=col, lw=1.8, zorder=7)
        ax.plot(M[0, 1], M[0, 2], "o", ms=6, mfc="white", mec=col, mew=1.8, zorder=8)
        fh = Q["hear"].get(k)
        heard = f"heard the drone at {fh['t']:.0f} s" if fh else "never heard the drone"
        if k in Q["rep"]:
            q = Q["rep"][k]
            ax.plot([q["drone"][0], q["who"]["xy"][0]], [q["drone"][1], q["who"]["xy"][1]], color=INK, lw=0.8, ls=(0, (2, 2)), zorder=6)
            ax.plot(*q["who"]["xy"], marker="*", ms=17, color=col, mec="white", mew=1.1, zorder=10)
            lines.append((col, f"Thief {k + 1}: reported at {q['t']:.0f} s from {np.hypot(*(np.array(q['drone']) - q['who']['xy'])):.0f} m;\n{heard}"))
        else:
            ins = M[M[:, 3] > 0]; last = ins[-1] if len(ins) else M[-1]
            ax.plot(last[1], last[2], marker="X", ms=12, color=col, mec="white", mew=1.1, zorder=10)
            lines.append((col, f"Thief {k + 1}: MISSED; {heard}"))
    off = BADGE_OFF[Q["key"]]
    if Q["hole"] and Q["ret"]:
        H, S = np.array(Q["hole"]["xy"]), np.array(Q["ret"]["to"])
        ax.plot(*S, marker="D", ms=9, mfc="white", mec=INK, mew=1.6, zorder=9)
        ax.plot(*H, marker="o", ms=14, mfc="none", mec=INK, mew=1.4, zorder=9)
        ax.annotate("way in", H, xytext=(11, -12), textcoords="offset points", fontsize=9, color=INK2, path_effects=halo, zorder=11)
    for n, a, b in Q["ph"]:
        p = (0.0, 0.0) if n == 1 else (Q["ret"]["to"] if n == 2 else at(Q, (a + b) / 2))
        badge(ax, n, p, off.get(n, (22, 10)))
    y0 = 0.012 + 0.052 * max(1, len(lines))
    for i, (col, txt) in enumerate(lines):
        ax.plot([0.515], [y0 - 0.052 * i], marker="s", ms=8, color=col, transform=ax.transAxes, clip_on=False, zorder=12)
        ax.text(0.54, y0 - 0.052 * i + 0.012, txt, transform=ax.transAxes, va="top", fontsize=9.3, color=INK, path_effects=halo, zorder=12, linespacing=1.15)
    if not lines:
        ax.text(0.54, y0, "no thieves on this night", transform=ax.transAxes, va="top", fontsize=9.5, color=INK2, path_effects=halo, zorder=12)
    ax.set_title(Q["title"], loc="left", fontsize=12.5, color=INK, pad=24)
    who = f"{log['valid']} of {log['threats']} reported, " if log["threats"] else ""
    ax.text(0.0, 1.012, f"{who}{log['fa']} false alarms; {100 * log['coverage']:.1f} % of the field searched; landed at {T[-1]:.0f} s",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=9.8, color=INK2)
    if j == 0:
        ax.set_ylabel("north of dock (m)", fontsize=9, color=INK2)
    sx = fig.add_subplot(gs[1, j]); strip(sx, Q)
    tx = fig.add_subplot(gs[2, j]); tx.axis("off")
    y = 0.80
    for n, a, b in Q["ph"]:
        d = np.hypot(*(np.array(Q["ret"]["to"]) - Q["hole"]["xy"])) if (n == 2 and Q["hole"]) else 0.0
        txt = PHASE[n].format(d=d)
        tx.text(0.035, y, str(n), ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK, transform=tx.transAxes,
                bbox=dict(boxstyle="circle,pad=0.2", facecolor="white", edgecolor=INK, lw=1.1))
        tx.text(0.075, y + 0.045, txt, ha="left", va="top", fontsize=9.6, color=INK, transform=tx.transAxes, linespacing=1.15)
        tx.text(0.99, y + 0.045, f"{a:.0f}–{b:.0f} s", ha="right", va="top", fontsize=9.6, color=INK2, transform=tx.transAxes)
        y -= 0.265 if "\n" in txt else 0.165
handles = [Line2D([], [], color="#5a5a5a", lw=2.4, label="drone's path (shade = time, see the bar under each map)"),
           Line2D([], [], color=INK, lw=1.2, ls=(0, (2, 2)), label="hover circle over the dock"),
           Line2D([], [], color=INK, marker="D", mfc="white", ls="none", ms=8, mew=1.6, label="watching point"),
           Line2D([], [], color=INK2, marker="o", mfc="white", ls="none", ms=6, mew=1.8, label="thief first appears (outside the fence)"),
           Line2D([], [], color=INK2, lw=1.8, label="thief's path (one colour per thief)"),
           Line2D([], [], color=INK2, marker="*", ls="none", ms=13, label="reported (dashed line: from where)"),
           Polygon([[0, 0]], facecolor="#d9d9d9", label="solar panel tables")]
fig.legend(handles=handles, loc="lower center", ncol=7, fontsize=9.3, frameon=False, bbox_to_anchor=(0.5, 0.012), columnspacing=1.6, handletextpad=0.6)
fig.suptitle("The drone's moving line at night, as v228 flies it: three logged patrols", x=0.045, y=0.965, ha="left", fontsize=15, color=INK)
fig.text(0.045, 0.938, "The numbers on each map are the phases listed under it. The drone keeps its distance: it reports men from the thermal picture, from further than they can hear it.",
         ha="left", fontsize=10.5, color=INK2)
if MODE == "map":
    fig.savefig(out + ".png", bbox_inches="tight", pad_inches=0.25)
    print("wrote", out + ".png")
plt.close(fig)

# ------------------------------------------------------------------ animation: one GIF per night, one frame per patrol second
if MODE in ("gif", "frames"):
    for Q in [Q for Q in Qs if ONLY in (None, Q["key"])]:
        T, D, nf, seg = Q["T"], Q["D"], Q["nf"], Q["seg"]
        fig2 = plt.figure(figsize=(6.8, 9.6), dpi=84)
        g2 = fig2.add_gridspec(2, 1, height_ratios=[1.0, 0.07], hspace=0.13, left=0.10, right=0.97, top=0.945, bottom=0.07)
        ax = fig2.add_subplot(g2[0]); background(ax, Q); ax.set_ylabel("north of dock (m)", fontsize=9, color=INK2)
        sx = fig2.add_subplot(g2[1]); strip(sx, Q, stars=False)
        cursor, = sx.plot([0, 0], [-0.1, 1.15], color="#ec4647", lw=2.0, zorder=8)
        if Q["hole"] and Q["ret"]:
            way_in, = ax.plot([], [], marker="o", ms=14, mfc="none", mec=INK, mew=1.4, zorder=9)
        view = Polygon([[0, 0]], closed=True, facecolor="#f2a600", edgecolor="none", alpha=0.24, zorder=3); ax.add_patch(view)
        trail = LineCollection([], cmap=DRONE, linewidths=2.2, zorder=4); trail.set_clim(0, T_MAX); ax.add_collection(trail)
        dot, = ax.plot([], [], marker="^", ms=11, color=INK, mec="white", mew=1.0, zorder=11)
        mdot = {k: ax.plot([], [], "o", ms=8, color=THIEF[k % 3], mec="white", mew=1.0, zorder=9)[0] for k, _ in Q["men"]}
        mtr = {k: ax.plot([], [], color=THIEF[k % 3], lw=1.5, alpha=0.85, zorder=7)[0] for k, _ in Q["men"]}
        star = {}
        clock = ax.text(0.02, 0.985, "", transform=ax.transAxes, va="top", fontsize=12.5, color=INK, path_effects=halo, zorder=13)
        events = ax.text(0.02, 0.925, "", transform=ax.transAxes, va="top", fontsize=9.6, color=INK, path_effects=halo, zorder=13, linespacing=1.3)
        ax.text(0.975, 0.012, "▲ drone    ● thieves    ★ reported\nyellow fan: what the thermal\ncamera sees (drawn to 120 m)",
                transform=ax.transAxes, ha="right", fontsize=8.6, color=INK2, path_effects=halo, zorder=13, linespacing=1.3)
        ax.set_title(f"v228 night patrol: {Q['title'].lower()}", loc="left", fontsize=12, color=INK)

        def draw(i, Q=Q, T=T, D=D, nf=nf, seg=seg, view=view, trail=trail, dot=dot, mdot=mdot, mtr=mtr, star=star, clock=clock,
                 events=events, cursor=cursor, ax=ax):
            t = T[i]
            trail.set_segments(seg[:i]); trail.set_array(T[:i])
            dot.set_data([D[i, 0]], [D[i, 1]]); cursor.set_xdata([t, t])
            x = nf[max(0, i - 1)]
            if i >= 1 and x["hag"] > 6.0:
                hd, lo, hi = math.radians(x["heading"]), -(x["tilt"] - HALF_V), -(x["tilt"] + HALF_V)
                near = x["hag"] / math.tan(math.radians(min(lo, 89.0)))
                far = SEE_M if hi <= 0.5 else min(SEE_M, x["hag"] / math.tan(math.radians(hi)))
                a = np.radians(np.linspace(-HALF_H, HALF_H, 9)) + hd
                view.set_xy(np.vstack([np.c_[D[i, 0] + far * np.sin(a), D[i, 1] + far * np.cos(a)],
                                       np.c_[D[i, 0] + near * np.sin(a[::-1]), D[i, 1] + near * np.cos(a[::-1])]]))
            else:
                view.set_xy([[0, 0]])
            msg = []
            if Q["hole"] and Q["ret"] and Q["hole"]["t"] <= t:
                way_in.set_data([Q["hole"]["xy"][0]], [Q["hole"]["xy"][1]])
                msg.append((Q["hole"]["t"], f"{Q['hole']['t']:.0f} s: men seen at the fence, the drone stands off"))
            for k, M in Q["men"]:
                sel = M[M[:, 0] <= t]
                if len(sel):
                    mdot[k].set_data([sel[-1, 1]], [sel[-1, 2]]); mtr[k].set_data(sel[:, 1], sel[:, 2])
                q = Q["rep"].get(k)
                if q and q["t"] <= t:
                    if k not in star:
                        star[k] = ax.plot(*q["who"]["xy"], marker="*", ms=18, color=THIEF[k % 3], mec="white", mew=1.2, zorder=10)[0]
                    msg.append((q["t"], f"{q['t']:.0f} s: Thief {k + 1} reported"))
            n = next((n for n, a, b in Q["ph"] if a <= t < b), 5)
            clock.set_text(f"t = {t:.0f} s    {n}  {SHORT[n]}")
            events.set_text("\n".join(m for _, m in sorted(msg)))
            return []

        if MODE == "frames":
            for t in (30, 60, 90, 130, 180, 260, 336, 350):
                draw(int(np.argmin(np.abs(T - t))))
                fig2.savefig(f"{out}_{Q['key']}_t{t:03d}.png")
            print("wrote stills for", Q["key"])
        else:
            frames = list(range(0, len(T), 2)) + [len(T) - 1] * 18
            anim = FuncAnimation(fig2, draw, frames=frames, interval=70)
            anim.save(f"{out}_{Q['key']}.gif", writer=PillowWriter(fps=14))
            print("wrote", f"{out}_{Q['key']}.gif")
        plt.close(fig2)
