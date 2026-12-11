"""The night moving line of the lane patrol as v100 flies it: three logged nights side by side (nobody comes / one
thief / a crew of three; the same nights as viz/night_line.py draws for v228), plus one animated GIF per night.
  /venv/main/bin/python viz/night_line_v100.py OUT_PREFIX                     the three-night map (PNG)
  /venv/main/bin/python viz/night_line_v100.py OUT_PREFIX gif [empty|lone|crew]   the animations only (one frame a second)
  /venv/main/bin/python viz/night_line_v100.py OUT_PREFIX frames [KEY]           a few still frames of each animation, to check
Inputs are fixed below: viz/fly_line.py logs (poses = drone and camera every 0.5 s, reads = zoom close-ups, timeline = the
thieves each second) and the site maps made by viz/site_dump.py SEED viz/site_SEED.json (with v100's planned sweeps)."""
import sys, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from matplotlib import patheffects as pe
from matplotlib.animation import FuncAnimation, PillowWriter

out = sys.argv[1]
MODE = sys.argv[2] if len(sys.argv) > 2 else "map"
ONLY = sys.argv[3] if len(sys.argv) > 3 else None
R = "/root/swarm_dev/"
LOGS = os.environ.get("LOGS", R + "c40/viz100n/")
EMPTY, LONE, CREW = "99359029510229634561101274467724335708", "117700609354201196995342406071838352825", "230435639654695543261532580947027601392"
PANELS = [
    dict(key="empty", title="NOBODY COMES", log=LOGS + f"{EMPTY}.json", site=R + f"viz/site_{EMPTY}.json"),
    dict(key="lone", title="ONE THIEF", log=LOGS + f"{LONE}.json", site=R + f"viz/site_{LONE}.json"),
    dict(key="crew", title="A CREW OF THREE", log=LOGS + f"{CREW}.json", site=R + f"viz/site_{CREW}.json"),
]
PANELS = [P for P in PANELS if os.path.exists(P["log"])]
INK, INK2, GRID = "#191919", "#666666", "#9c9c9c"
THIEF = ["#257de0", "#f47230", "#00b894"]                    # categorical slots 1-3 (validated all-pairs)
BAD = "#ec4647"                                              # status: false alarm
DRONE = LinearSegmentedColormap.from_list("drone", ["#c6c6c6", "#191919"])   # one neutral hue, light -> dark = time
T_MAX = 380.0
SEE_M = 120.0                                                # the view is drawn out to here
halo = [pe.withStroke(linewidth=3, foreground="white")]
PHASE = {1: "First sweep: zigzag through the whole park\non lanes {lane:.0f} m apart, {hag:.0f} m above the ground",
         2: "Second sweep: {second}",
         3: "Third sweep begun, cut short by the clock",
         4: "Fly home and land"}
SHORT = {1: "first sweep", 2: "second sweep", 3: "third sweep (cut short)", 4: "home"}
VERB = {"hide": "hid", "run": "ran", "freeze": "froze", "work_on": "kept working", None: "no reaction"}
W1, W2 = 5.2, 1.9                                            # line width of the first sweep / of everything after it


def tpoly(cx, cy, L, W, hd):
    h = math.radians(hd); a = np.array([math.sin(h), math.cos(h)]); c = np.array([math.cos(h), -math.sin(h)]); o = np.array([cx, cy])
    return [o + sa * a * L / 2 + sc * c * W / 2 for sa, sc in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def prep(P):
    log, site = json.load(open(P["log"])), json.load(open(P["site"]))
    tl, poses = log["timeline"], log.get("poses") or []
    if poses:
        T = np.array([x["t"] for x in poses]); D = np.array([x["xyz"][:2] for x in poses])
    else:                                        # an older log: the drone each second from the thieves' timeline
        T = np.array([r[0] for r in tl]); D = np.array([r[1][:2] for r in tl])
    # the end of the first sweep = the drone reaches the last corner of the planned first route
    F, S = np.array(site["first"]), np.array(site["second"])
    t0 = 0.0
    for w in F:
        m = T >= t0
        near = np.where(np.hypot(*(D[m] - w).T) < 4.0)[0]
        if len(near):
            t0 = float(T[m][near[0]])
    t_first = t0
    homing = next((x["t"] for x in poses if x.get("homing")), None)
    if homing is None:
        m = T >= t_first
        near = np.where(np.hypot(*(D[m] - S[-1]).T) < 4.0)[0]
        homing = float(T[m][near[0]]) if len(near) else float(T[-1]) - 28.0
    # the end of the second sweep = the last corner of the planned second route, if the clock leaves time for more
    m = (T >= t_first) & (T < homing - 3.0)
    near = np.where(np.hypot(*(D[m] - S[-1]).T) < 4.0)[0]
    t_second = float(T[m][near[0]]) if len(near) else None
    ph = [(1, 0.0, t_first), (2, t_first, t_second if t_second is not None else homing)]
    if t_second is not None:
        ph.append((3, t_second, homing))
    ph.append((4, homing, float(T[-1])))
    # what the two wide cameras last showed at each pose (the agent is shown thermal and colour frames in turn)
    views, last = [], {}
    for x in poses:
        v = x.get("feed")
        if v:
            last[v["cam"]] = v
        views.append({c: w for c, w in last.items() if x["t"] - w["t"] < 1.2 and w["sees"]})
    men = []
    for k in range((len(tl[0]) - 2) if tl else 0):
        M = np.array([(r[0], r[2 + k][0], r[2 + k][1], r[2 + k][3]) for r in tl if r[2 + k] is not None], float)
        if len(M):
            men.append((k, M))
    rep = {q["who"]["thief"]: q for q in log["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    bad = [q for q in log["truth_reports"] if q["verdict"] != "valid"]
    hear = {}
    for k, v in (log.get("hear") or {}).items():
        if isinstance(v, dict) and v.get("first_hear"):
            did = v["reactions"][0][1] if v.get("reactions") else ("work_on" if v["first_hear"].get("reaction") == "work_on" else None)
            hear[int(k)] = dict(v["first_hear"], did=did)
    legs = np.diff(F, axis=0); L = np.hypot(*legs.T)
    u = legs[int(np.argmax(L))] / L.max()                              # along the lanes; lanes are every other leg
    step = F[2::2] - F[:-2:2]
    lane = float(np.median(np.abs(u[0] * step[:, 1] - u[1] * step[:, 0]))) if len(F) > 3 else 25.0
    same = len(F) == len(S) and np.allclose(S, F[::-1], atol=1.0)
    sweep = [x["hag"] for x in poses if x.get("hag") is not None and 30.0 < x["t"] < t_first]
    facts = dict(lane=lane, hag=float(np.median(sweep)) if sweep else 17.0,
                 second="the same lanes flown back\nthe other way" if same else "the whole park once more,\non lanes across the first")
    reads = [x for x in (log.get("reads") or []) if x.get("xy")]
    return dict(P, log=log, site=site, poses=poses, T=T, D=D, ph=ph, men=men, rep=rep, bad=bad, hear=hear, reads=reads, facts=facts, views=views,
                seg=np.stack([D[:-1], D[1:]], axis=1), lw=np.where(T[:-1] < t_first, W1, W2))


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
        for q in Q["bad"]:
            ax.plot(q["t"], 0.5, marker="X", ms=10, color=BAD, mec="white", mew=1.0, zorder=6)
    ax.set_xlim(0, T_MAX); ax.set_ylim(-0.1, 2.3); ax.set_yticks([])
    ax.set_xticks(range(0, 361, 60)); ax.tick_params(labelsize=8, colors=INK2, length=3)
    ax.set_xlabel("seconds since the start of the patrol", fontsize=9, color=INK2)
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#d4d4d4")


def at(Q, t):
    return Q["D"][int(np.argmin(np.abs(Q["T"] - t)))]


def why_missed(Q, k):
    mine = [x for x in Q["reads"] if x.get("true") == k]
    if not mine:
        return "never in a close-up"
    n = f"{len(mine)} close-ups" if len(mine) > 1 else f"one close-up at {mine[0]['t']:.0f} s"
    if not any(x.get("inside") for x in mine):
        return f"{n},\nwhile he was still outside the fence"
    return f"{n}\ndid not confirm him"


def footprint(v, hag):
    """The patch of ground one camera frame shows (flat ground, drawn out to SEE_M)."""
    fwd = np.array(v["fwd"]); hd = math.atan2(fwd[0], fwd[1]); tilt = math.degrees(math.asin(-fwd[2]))
    half_v = v["vfov"] / 2.0; half_h = math.degrees(math.atan(math.tan(math.radians(half_v)) * v["w"] / v["h"]))
    near = hag / math.tan(math.radians(min(tilt + half_v, 89.0)))
    far = SEE_M if tilt - half_v <= 0.5 else min(SEE_M, hag / math.tan(math.radians(tilt - half_v)))
    a = np.radians(np.linspace(-half_h, half_h, 9)) + hd
    e = np.array(v["eye"][:2])
    return np.vstack([np.c_[e[0] + far * np.sin(a), e[1] + far * np.cos(a)], np.c_[e[0] + near * np.sin(a[::-1]), e[1] + near * np.cos(a[::-1])]])


def heard_text(fh, missed):
    """Two label lines for one thief: the verdict line's tail and the hearing story."""
    if not fh:
        return "never heard it"
    did = VERB.get(fh.get("did"), fh.get("did"))
    if fh.get("seen_before"):
        return f"heard it at {fh['t']:.0f} s from {fh['dist']:.0f} m: {did}"
    return f"heard it at {fh['t']:.0f} s from {fh['dist']:.0f} m,\nbefore any picture of him: {did}"


Qs = [prep(P) for P in PANELS]
n_pan = len(Qs)

# ------------------------------------------------------------------ static figure: three nights
BADGE_OFF = {"empty": {1: (-26, 10), 2: (26, 10), 4: (28, 2)}, "lone": {1: (-26, 10), 2: (26, 10), 3: (26, 12), 4: (26, 4)},
             "crew": {1: (-26, 10), 2: (26, 10), 4: (-28, 8)}}
fig = plt.figure(figsize=(19.0 * n_pan / 3, 13.4), dpi=120 if MODE == "map" else 20)
gs = fig.add_gridspec(3, n_pan, height_ratios=[1.0, 0.055, 0.15], hspace=0.16, wspace=0.10, left=0.045 * 3 / n_pan, right=0.985, top=0.895, bottom=0.085)
for j, Q in enumerate(Qs):
    ax = fig.add_subplot(gs[0, j]); background(ax, Q)
    T, D, log = Q["T"], Q["D"], Q["log"]
    lc = LineCollection(Q["seg"], cmap=DRONE, linewidths=Q["lw"], zorder=4, capstyle="round"); lc.set_array(T[:-1]); lc.set_clim(0, T_MAX); ax.add_collection(lc)
    step = max(1, int(round(11.0 / max(1e-6, float(np.median(np.diff(T)))))))          # an arrow every 11 s
    for i in range(step, len(D) - step // 3 - 1, step):
        k = i + max(1, step // 6)
        if np.hypot(*(D[k] - D[i])) > 4.0:
            ax.annotate("", D[k], D[i], arrowprops=dict(arrowstyle="-|>", color=DRONE(T[i] / T_MAX), lw=1.3, mutation_scale=11), zorder=5)
    marks = []                                   # a time mark each minute; the sweeps retrace each other, so marks can coincide
    for t in range(60, int(Q["ph"][-1][1]), 60):          # during the sweeps only
        p = at(Q, t)
        g = next((g for g in marks if np.hypot(*(g["p"] - p)) < 7.0), None)
        if g is None:
            marks.append(dict(p=p, ts=[t]))
        else:
            g["ts"].append(t)
    for g in marks:
        left = np.hypot(*g["p"]) < 15.0          # beside the dock: keep clear of its label
        ax.plot(*g["p"], "o", ms=4, color=DRONE(g["ts"][-1] / T_MAX), mec="white", mew=0.6, zorder=6)
        ax.annotate(" / ".join(f"{t} s" for t in g["ts"]), g["p"], xytext=(-5, 5) if left else (5, 5), ha="right" if left else "left",
                    textcoords="offset points", fontsize=8.3, color=INK2, path_effects=halo, zorder=9)
    ax.annotate("Dock", (0, 0), xytext=(9, 6), textcoords="offset points", fontsize=9.5, color=INK, path_effects=halo, zorder=9)
    if Q["reads"]:
        cx = np.array([x["xy"] for x in Q["reads"]])
        ax.scatter(cx[:, 0], cx[:, 1], s=26, facecolors="none", edgecolors=INK, linewidths=0.9, zorder=6)
    lines = []
    for k, M in Q["men"]:
        col = THIEF[k % 3]
        ax.plot(M[:, 1], M[:, 2], color=col, lw=1.8, zorder=7)
        ax.plot(M[0, 1], M[0, 2], "o", ms=6, mfc="white", mec=col, mew=1.8, zorder=8)
        fh = Q["hear"].get(k)
        if fh:
            ax.plot(*fh["man"], marker="D", ms=8, mfc="white", mec=col, mew=1.8, zorder=9)
        if k in Q["rep"]:
            q = Q["rep"][k]
            ax.plot([q["drone"][0], q["who"]["xy"][0]], [q["drone"][1], q["who"]["xy"][1]], color=INK, lw=0.8, ls=(0, (2, 2)), zorder=6)
            ax.plot(*q["who"]["xy"], marker="*", ms=17, color=col, mec="white", mew=1.1, zorder=10)
            lines.append((col, f"Thief {k + 1}: reported at {q['t']:.0f} s from {np.hypot(*(np.array(q['drone']) - q['who']['xy'])):.0f} m;\n{heard_text(fh, False)}"))
        else:
            ins = M[M[:, 3] > 0]; last = ins[-1] if len(ins) else M[-1]
            ax.plot(last[1], last[2], marker="X", ms=12, color=col, mec="white", mew=1.1, zorder=10)
            lines.append((col, f"Thief {k + 1}: MISSED; {why_missed(Q, k)};\n{heard_text(fh, True)}"))
    for q in Q["bad"]:
        ax.plot(*q["drone"][:2], marker="X", ms=11, color=BAD, mec="white", mew=1.1, zorder=10)
        lines.append((BAD, f"False alarm at {q['t']:.0f} s\n(the cross marks where the drone was)"))
    off = BADGE_OFF[Q["key"]]
    for n, a, b in Q["ph"]:
        if n == 4:                               # half way home (the mid-time of this phase is the landing itself)
            m = (T >= a) & (T <= b); far = np.hypot(*D[m].T)
            anchor = D[m][int(np.argmin(np.abs(far - far[0] / 2.0)))]
        else:
            anchor = at(Q, (a + b) / 2)
        badge(ax, n, anchor, off.get(n, (22, 10)))
    hts = [0.016 + 0.0185 * (txt.count("\n") + 1) for _, txt in lines]
    y = 0.022 + sum(hts)
    if not Q["men"]:
        ax.text(0.54, y + 0.03, "no thieves on this night", transform=ax.transAxes, va="top", fontsize=9.5, color=INK2, path_effects=halo, zorder=12)
    for (col, txt), h in zip(lines, hts):
        ax.plot([0.455], [y - 0.012], marker="s", ms=8, color=col, transform=ax.transAxes, clip_on=False, zorder=12)
        ax.text(0.48, y, txt, transform=ax.transAxes, va="top", fontsize=9.0, color=INK, path_effects=halo, zorder=12, linespacing=1.15)
        y -= h
    ax.set_title(Q["title"], loc="left", fontsize=12.5, color=INK, pad=24)
    who = f"{log['valid']} of {log['threats']} reported, " if log["threats"] else ""
    cov = f"{100 * log['coverage']:.1f} % of the field searched; " if log.get("coverage") is not None else ""
    ax.text(0.0, 1.012, f"{who}{log['fa']} false alarms; {cov}landed at {T[-1]:.0f} s",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=9.8, color=INK2)
    if j == 0:
        ax.set_ylabel("north of dock (m)", fontsize=9, color=INK2)
    sx = fig.add_subplot(gs[1, j]); strip(sx, Q)
    tx = fig.add_subplot(gs[2, j]); tx.axis("off")
    y = 0.80
    for n, a, b in Q["ph"]:
        txt = PHASE[n].format(**Q["facts"])
        tx.text(0.035, y, str(n), ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK, transform=tx.transAxes,
                bbox=dict(boxstyle="circle,pad=0.2", facecolor="white", edgecolor=INK, lw=1.1))
        tx.text(0.075, y + 0.05, txt, ha="left", va="top", fontsize=9.6, color=INK, transform=tx.transAxes, linespacing=1.15)
        tx.text(0.99, y + 0.05, f"{a:.0f}–{b:.0f} s", ha="right", va="top", fontsize=9.6, color=INK2, transform=tx.transAxes)
        y -= 0.30 if "\n" in txt else 0.19
    if Q["reads"]:
        tx.text(0.075, y + 0.05, f"On the way: {len(Q['reads'])} zoom close-ups of possible men (the small circles)", ha="left", va="top", fontsize=9.6, color=INK2, transform=tx.transAxes)
handles = [Line2D([], [], color="#9a9a9a", lw=W1, label="drone's path, first sweep (shade = time, see the bar)"),
           Line2D([], [], color="#333333", lw=W2, label="drone's path, second sweep and the way home"),
           Line2D([], [], color=INK, marker="o", mfc="none", ls="none", ms=6, mew=0.9, label="zoom close-up aimed here"),
           Line2D([], [], color=INK2, marker="o", mfc="white", ls="none", ms=6, mew=1.8, label="thief first appears (outside the fence)"),
           Line2D([], [], color=INK2, lw=1.8, label="thief's path (one colour per thief)"),
           Line2D([], [], color=INK2, marker="D", mfc="white", ls="none", ms=7, mew=1.8, label="where he first heard the drone"),
           Line2D([], [], color=INK2, marker="*", ls="none", ms=13, label="reported (dashed line: from where)"),
           Line2D([], [], color=INK2, marker="X", ls="none", ms=10, label="missed (last place inside)"),
           Polygon([[0, 0]], facecolor="#d9d9d9", label="solar panel tables")]
fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=9.3, frameon=False, bbox_to_anchor=(0.5, 0.004), columnspacing=1.8, handletextpad=0.6)
fig.suptitle("The drone's moving line at night, as v100 flies it: three logged patrols", x=0.045 * 3 / n_pan, y=0.965, ha="left", fontsize=15, color=INK)
fig.text(0.045 * 3 / n_pan, 0.938, "The numbers on each map are the phases listed under it. The drone flies lanes over the whole park twice and aims its zoom camera at whatever looks like a man; the men hear it when it comes near.",
         ha="left", fontsize=10.5, color=INK2)
if MODE == "map":
    fig.savefig(out + ".png", bbox_inches="tight", pad_inches=0.25)
    print("wrote", out + ".png")
plt.close(fig)

# ------------------------------------------------------------------ animation: one GIF per night, one frame per patrol second
if MODE in ("gif", "frames"):
    for Q in [Q for Q in Qs if ONLY in (None, Q["key"])]:
        T, D, poses, seg = Q["T"], Q["D"], Q["poses"], Q["seg"]
        fig2 = plt.figure(figsize=(6.8, 9.6), dpi=84)
        g2 = fig2.add_gridspec(2, 1, height_ratios=[1.0, 0.07], hspace=0.13, left=0.10, right=0.97, top=0.945, bottom=0.07)
        ax = fig2.add_subplot(g2[0]); background(ax, Q); ax.set_ylabel("north of dock (m)", fontsize=9, color=INK2)
        sx = fig2.add_subplot(g2[1]); strip(sx, Q, stars=False)
        cursor, = sx.plot([0, 0], [-0.1, 1.15], color=BAD, lw=2.0, zorder=8)
        view = {"colour": Polygon([[0, 0]], closed=True, facecolor="#f2a600", edgecolor="none", alpha=0.16, zorder=3),
                "thermal": Polygon([[0, 0]], closed=True, facecolor="#f2a600", edgecolor="none", alpha=0.30, zorder=3)}
        for patch in view.values():
            ax.add_patch(patch)
        trail = LineCollection([], cmap=DRONE, linewidths=2.0, zorder=4, capstyle="round"); trail.set_clim(0, T_MAX); ax.add_collection(trail)
        zoom_sc = ax.scatter([], [], s=26, facecolors="none", edgecolors=INK, linewidths=0.9, zorder=6)
        zoom_ln, = ax.plot([], [], color=INK, lw=1.2, zorder=10)
        dot, = ax.plot([], [], marker="^", ms=11, color=INK, mec="white", mew=1.0, zorder=11)
        mdot = {k: ax.plot([], [], "o", ms=8, color=THIEF[k % 3], mec="white", mew=1.0, zorder=9)[0] for k, _ in Q["men"]}
        mtr = {k: ax.plot([], [], color=THIEF[k % 3], lw=1.5, alpha=0.85, zorder=7)[0] for k, _ in Q["men"]}
        star, dia = {}, {}
        clock = ax.text(0.02, 0.985, "", transform=ax.transAxes, va="top", fontsize=12.5, color=INK, path_effects=halo, zorder=13)
        events = ax.text(0.02, 0.925, "", transform=ax.transAxes, va="top", fontsize=9.4, color=INK, path_effects=halo, zorder=13, linespacing=1.3)
        ax.text(0.975, 0.012, "▲ drone    ● thieves    ★ reported    ◇ heard the drone\n○ zoom close-up (line: being taken)\nyellow: what the cameras see\n(dark = thermal, light = colour)",
                transform=ax.transAxes, ha="right", fontsize=8.6, color=INK2, path_effects=halo, zorder=13, linespacing=1.3)
        ax.set_title(f"v100 night patrol: {Q['title'].lower()}", loc="left", fontsize=12, color=INK)

        def draw(i, Q=Q, T=T, D=D, poses=poses, seg=seg, view=view, trail=trail, dot=dot, mdot=mdot, mtr=mtr, star=star, dia=dia, clock=clock,
                 events=events, cursor=cursor, ax=ax, zoom_sc=zoom_sc, zoom_ln=zoom_ln):
            t = T[i]
            trail.set_segments(seg[:i]); trail.set_array(T[:i]); trail.set_linewidths(Q["lw"][:i] if i else [W2])
            dot.set_data([D[i, 0]], [D[i, 1]]); cursor.set_xdata([t, t])
            x = poses[i] if poses else None
            for cam, patch in view.items():
                v = Q["views"][i].get(cam) if x else None
                patch.set_xy(footprint(v, x["hag"]) if v and (x.get("hag") or 0.0) > 6.0 else [[0, 0]])
            z = [r for r in Q["reads"] if r["t"] <= t]
            zoom_sc.set_offsets(np.array([r["xy"] for r in z]) if z else np.zeros((0, 2)))
            now = [r for r in z if t - r["t"] < 1.6]
            zoom_ln.set_data(*(([D[i, 0], now[-1]["xy"][0]], [D[i, 1], now[-1]["xy"][1]]) if now else ([], [])))
            msg = []
            for k, M in Q["men"]:
                sel = M[M[:, 0] <= t]
                if len(sel):
                    mdot[k].set_data([sel[-1, 1]], [sel[-1, 2]]); mtr[k].set_data(sel[:, 1], sel[:, 2])
                fh = Q["hear"].get(k)
                if fh and fh["t"] <= t:
                    if k not in dia:
                        dia[k] = ax.plot(*fh["man"], marker="D", ms=8, mfc="white", mec=THIEF[k % 3], mew=1.8, zorder=8)[0]
                    msg.append((fh["t"], f"{fh['t']:.0f} s: Thief {k + 1} hears the drone ({VERB.get(fh.get('did'), fh.get('did'))})"))
                q = Q["rep"].get(k)
                if q and q["t"] <= t:
                    if k not in star:
                        star[k] = ax.plot(*q["who"]["xy"], marker="*", ms=18, color=THIEF[k % 3], mec="white", mew=1.2, zorder=10)[0]
                    msg.append((q["t"], f"{q['t']:.0f} s: Thief {k + 1} reported"))
            for q in Q["bad"]:
                if q["t"] <= t:
                    msg.append((q["t"], f"{q['t']:.0f} s: false alarm"))
            if i >= len(T) - 1:
                for k, _ in Q["men"]:
                    if k not in Q["rep"]:
                        msg.append((1e9, f"landed: Thief {k + 1} was never reported"))
            n = next((n for n, a, b in Q["ph"] if a <= t < b), 4)
            clock.set_text(f"t = {t:.0f} s    {n}  {SHORT[n]}    close-ups: {len(z)}")
            events.set_text("\n".join(m for _, m in sorted(msg)))
            return []

        if MODE == "frames":
            for t in (30, 60, 100, 140, 180, 260, 336, 400):
                draw(int(np.argmin(np.abs(T - t))))
                fig2.savefig(f"{out}_{Q['key']}_t{t:03d}.png")
            print("wrote stills for", Q["key"])
        else:
            stepf = max(1, int(round(1.0 / max(1e-6, float(np.median(np.diff(T)))))))
            frames = list(range(0, len(T), stepf)) + [len(T) - 1] * 18
            anim = FuncAnimation(fig2, draw, frames=frames, interval=70)
            anim.save(f"{out}_{Q['key']}.gif", writer=PillowWriter(fps=14))
            print("wrote", f"{out}_{Q['key']}.gif")
        plt.close(fig2)
