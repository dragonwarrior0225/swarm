"""v233 (candidate) next to v228 (live zip) on the same crew nights: the drone's moving line, the thermal detections and
what was reported, plus one animated GIF of v233 with the camera view and the detections of each moment.
  /venv/main/bin/python viz/v233_line.py OUT_PREFIX                 the comparison map (PNG)
  /venv/main/bin/python viz/v233_line.py OUT_PREFIX frames KEY      a few stills of the v233 animation of night KEY (A/B/C)
  /venv/main/bin/python viz/v233_line.py OUT_PREFIX gif KEY         the animation (one frame a second)
Logs: the dev screen flights c40/dcrew_v228 and c40/dcrew_v233 (collect202: nframes = drone pose + thermal detections every
0.5 s, tframes = truth boxes, timeline = the thieves each second, nlog = patrol events); site maps from viz/site_dump.py.
Colour carries the outcome (reported / missed), numbers carry identity: five validated distinct hues do not exist."""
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
ONLY = sys.argv[3] if len(sys.argv) > 3 else "A"
R = "/root/swarm_dev/"
NIGHTS = [
    dict(key="A", seed="232341714531927643130622556571572482352", title="Crew of 4, standing close together"),
    dict(key="B", seed="193658466758544358985907302595028734439", title="Crew of 4 that splits up"),
    dict(key="C", seed="113555232792862356468904221025503453356", title="Crew of 5, spread out (v233 does worse here)"),
]
ARMS = [("v228", "c40/dcrew_v228", "v228 — live zip"), ("v233", "c40/dcrew_v233", "v233 — candidate (closer station)")]
INK, INK2 = "#191919", "#666666"
OK, MISS, OTHER = "#257de0", "#f47230", "#b4b4b4"        # categorical slots 1-2 (validated pair) + neutral for non-thieves
DRONE = LinearSegmentedColormap.from_list("drone", ["#c6c6c6", "#191919"])
T_MAX = 380.0
HALF_H = math.degrees(math.atan(math.tan(math.radians(22.5)) * 640 / math.hypot(640, 512)))
HALF_V = math.degrees(math.atan(math.tan(math.radians(22.5)) * 512 / math.hypot(640, 512)))
SEE_M = 120.0
halo = [pe.withStroke(linewidth=3, foreground="white")]


def tpoly(cx, cy, L, W, hd):
    h = math.radians(hd); a = np.array([math.sin(h), math.cos(h)]); c = np.array([math.cos(h), -math.sin(h)]); o = np.array([cx, cy])
    return [o + sa * a * L / 2 + sc * c * W / 2 for sa, sc in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def prep(night, arm):
    log = json.load(open(R + f"{arm[1]}/{night['seed']}.json"))
    site = json.load(open(R + f"viz/site_{night['seed']}.json"))
    nf = log["nframes"]
    T = np.array([0.0] + [x["t"] for x in nf]); D = np.array([[0.0, 0.0]] + [x["eye"][:2] for x in nf])
    truth = {round(x["t"], 2): x for x in log["tframes"]}
    dets = []                                   # (t, x, y, thief id or -1, score)
    for x in nf:
        labs = (truth.get(round(x["t"], 2)) or {}).get("labs") or []
        for q in x["dets"]:
            if q[0] != 0 or q[1] < 0.5:
                continue
            box = q[2:6]
            best = max(labs, key=lambda l: iou(box, l[2:6]), default=None)
            k = int(best[1]) if best is not None and best[0] == "thief" and iou(box, best[2:6]) >= 0.3 else -1
            dets.append((x["t"], q[6], q[7], k, q[1]))
    dets = np.array(dets, float) if dets else np.zeros((0, 5))
    tl = log["timeline"]
    men = []
    for k in range((len(tl[0]) - 2) if tl else 0):
        M = np.array([(r[0], r[2 + k][0], r[2 + k][1], r[2 + k][3]) for r in tl if r[2 + k] is not None], float)
        if len(M):
            men.append((k, M))
    rep = {}
    for q in log["truth_reports"]:
        if q["verdict"] == "valid" and q.get("who"):
            rep.setdefault(q["who"]["thief"], q)
    bad = [q for q in log["truth_reports"] if q["verdict"] != "valid"]
    nl = log.get("nlog") or []
    hole = next((e for e in nl if e["what"] == "hole"), None)
    ret = next((e for e in nl if e["what"] == "retreat"), None)
    near = [e for e in nl if e["what"] == "crew near"]
    hold = [e for e in nl if e["what"] in ("crew hold", "crew hold end")]
    return dict(night=night, arm=arm, log=log, site=site, nf=nf, T=T, D=D, dets=dets, men=men, rep=rep, bad=bad, hole=hole,
                ret=ret, near=near, hold=hold, seg=np.stack([D[:-1], D[1:]], axis=1))


def background(ax, Q):
    f = np.array(Q["site"]["fence"])
    ax.add_patch(Polygon(f, closed=True, facecolor="#f4f4f2", edgecolor=INK2, lw=1.1, zorder=0))
    for t_ in Q["site"]["tables"]:
        ax.add_patch(Polygon(tpoly(*t_), closed=True, facecolor="#dedede", edgecolor="none", zorder=1))
    for t_ in Q["site"]["buildings"]:
        ax.add_patch(Polygon(tpoly(*t_), closed=True, facecolor="#9c9c9c", edgecolor="none", zorder=1))
    ax.plot(0, 0, "s", ms=9, color=INK, zorder=8)
    ax.annotate("Dock", (0, 0), xytext=(9, -12), textcoords="offset points", fontsize=9, color=INK, path_effects=halo, zorder=9)
    pad = 10
    ax.set_xlim(f[:, 0].min() - pad, f[:, 0].max() + pad); ax.set_ylim(f[:, 1].min() - pad, f[:, 1].max() + pad); ax.set_aspect("equal")
    ax.tick_params(labelsize=8, colors=INK2)
    for sp in ax.spines.values():
        sp.set_color("#d4d4d4")


def summary(Q):
    log = Q["log"]
    n_rep = len(Q["rep"]); thr = int(log["threats"]); miss = thr - n_rep; fa = len(Q["bad"])
    mist = miss + fa
    return (f"{n_rep} of {thr} reported · {miss} missed · {fa} false alarm{'s' if fa != 1 else ''} → {mist} mistake{'s' if mist != 1 else ''}"
            f"\n{100 * log['coverage']:.0f} % of the park searched · landed at {Q['T'][-1]:.0f} s")


def men_layer(ax, Q, labels=True):
    for k, M in Q["men"]:
        col = OK if k in Q["rep"] else MISS
        ax.plot(M[:, 1], M[:, 2], color=col, lw=1.6, zorder=7, solid_capstyle="round")
        ax.plot(M[0, 1], M[0, 2], "o", ms=5, mfc="white", mec=col, mew=1.5, zorder=8)
        if k in Q["rep"]:
            q = Q["rep"][k]
            ax.plot([q["drone"][0], q["who"]["xy"][0]], [q["drone"][1], q["who"]["xy"][1]], color=INK, lw=0.7, ls=(0, (2, 2)), zorder=6)
            p = q["who"]["xy"]
            ax.plot(*p, marker="*", ms=16, color=OK, mec="white", mew=1.0, zorder=10)
        else:
            ins = M[M[:, 3] > 0]; p = (ins[-1] if len(ins) else M[-1])[1:3]
            ax.plot(*p, marker="X", ms=11, color=MISS, mec="white", mew=1.0, zorder=10)
        if labels:
            ax.annotate(str(k + 1), p, xytext=(7, 6), textcoords="offset points", fontsize=8.5, fontweight="bold", color=INK,
                        path_effects=halo, zorder=12)
    for q in Q["bad"]:
        p = (q.get("who") or {}).get("xy") or q["drone"]
        ax.plot(*p, marker="o", ms=15, mfc="none", mec=INK, mew=1.8, zorder=11)
        ax.plot(*p, marker="x", ms=8, color=INK, mew=1.8, zorder=11)


def stations(ax, Q):
    if Q["ret"]:
        ax.plot(*Q["ret"]["to"], marker="D", ms=8, mfc="white", mec=INK, mew=1.5, zorder=9)
    for e in Q["near"]:
        ax.plot(*e["to"], marker="D", ms=7, mfc=INK, mec="white", mew=0.8, zorder=9)


# ------------------------------------------------------------------ static comparison: 3 nights x (v228 map, zoom | v233 map, zoom)
def zoom_box(Qs):
    """Square around where the identity work happens: stations, reports, false alarms and the bulk (10-90 %) of the
    thieves' detections, from both arms so the two zooms of a night match."""
    pts = []
    for Q in Qs:
        pts += [q["who"]["xy"] for q in Q["rep"].values()] + [e["to"] for e in Q["near"]]
        pts += [(q.get("who") or {}).get("xy") or q["drone"] for q in Q["bad"]]
        if Q["ret"]:
            pts.append(Q["ret"]["to"])
        d = Q["dets"][Q["dets"][:, 3] >= 0]
        if len(d):
            pts += list(np.quantile(d[:, 1:3], [0.1, 0.9], axis=0))
    P = np.array(pts, float)
    lo, hi = P.min(axis=0) - 7.0, P.max(axis=0) + 7.0
    c, h = (lo + hi) / 2, max(20.0, max(hi - lo) / 2)
    return c - h, c + h


if MODE == "map":
    fig = plt.figure(figsize=(21.0, 19.5), dpi=105)
    gs = fig.add_gridspec(3, 4, width_ratios=[0.78, 1.0, 0.78, 1.0], hspace=0.36, wspace=0.12, left=0.035, right=0.99, top=0.885, bottom=0.075)
    for i, night in enumerate(NIGHTS):
        Qs = [prep(night, arm) for arm in ARMS]
        zlo, zhi = zoom_box(Qs)
        for j, (Q, arm) in enumerate(zip(Qs, ARMS)):
            ax = fig.add_subplot(gs[i, 2 * j]); background(ax, Q)
            lc = LineCollection(Q["seg"], cmap=DRONE, linewidths=2.0, zorder=4, capstyle="round"); lc.set_array(Q["T"][:-1]); lc.set_clim(0, T_MAX)
            ax.add_collection(lc)
            stations(ax, Q)
            men_layer(ax, Q, labels=False)
            ax.add_patch(plt.Rectangle(zlo, *(zhi - zlo), facecolor="none", edgecolor=INK, lw=1.0, ls=(0, (4, 2)), zorder=13))
            ax.set_title(arm[2], loc="left", fontsize=12, color=INK, pad=34, fontweight="bold" if j else None)
            ax.text(0.0, 1.012, summary(Q), transform=ax.transAxes, ha="left", va="bottom", fontsize=9.6, color=INK2, linespacing=1.3)
            if j == 0:
                ax.text(0.0, 1.16, f"Night {night['key']}: {night['title']}", transform=ax.transAxes, ha="left", va="bottom",
                        fontsize=13.5, color=INK)
            zx = fig.add_subplot(gs[i, 2 * j + 1]); background(zx, Q)
            zx.set_xlim(zlo[0], zhi[0]); zx.set_ylim(zlo[1], zhi[1])
            d = Q["dets"]
            other = d[d[:, 3] < 0]; ok = d[np.isin(d[:, 3], list(Q["rep"]))]; ms = d[(d[:, 3] >= 0) & ~np.isin(d[:, 3], list(Q["rep"]))]
            lc2 = LineCollection(Q["seg"], cmap=DRONE, linewidths=1.6, zorder=4, capstyle="round"); lc2.set_array(Q["T"][:-1]); lc2.set_clim(0, T_MAX)
            zx.add_collection(lc2)
            for k, M in Q["men"]:
                zx.plot(M[:, 1], M[:, 2], color=OK if k in Q["rep"] else MISS, lw=0.9, alpha=0.7, zorder=5)
            zx.scatter(other[:, 1], other[:, 2], s=9, color=OTHER, alpha=0.6, lw=0, zorder=6)
            zx.scatter(ok[:, 1], ok[:, 2], s=9, color=OK, alpha=0.30, lw=0, zorder=6)
            zx.scatter(ms[:, 1], ms[:, 2], s=11, color=MISS, alpha=0.55, lw=0, zorder=7)
            stations(zx, Q)
            men_layer(zx, Q, labels=True)
            n_ok = {k: int(np.sum(d[:, 3] == k)) for k, _ in Q["men"]}
            txt = "thermal detections per thief: " + ", ".join(f"{k + 1}: {n_ok[k]}" for k, _ in Q["men"])
            zx.set_title("zoom on the crew (dashed box)", loc="left", fontsize=10.5, color=INK2, pad=22)
            zx.text(0.0, 1.012, txt, transform=zx.transAxes, ha="left", va="bottom", fontsize=9.2, color=INK2)
            if j == 0 and i == 0:
                ax.set_ylabel("north of dock (m)", fontsize=9, color=INK2)
    handles = [Line2D([], [], color="#5a5a5a", lw=2.0, label="drone's path (light → dark = time)"),
               Line2D([], [], color=INK, marker="D", mfc="white", ls="none", ms=7, mew=1.5, label="first watching point"),
               Line2D([], [], color=INK, marker="D", mfc=INK, mec="white", ls="none", ms=7, label="v233: station moved to 50 m from the crew"),
               Line2D([], [], color=OK, lw=1.6, marker="*", ms=12, mec="white", label="thief reported (★ where; dashed: from where)"),
               Line2D([], [], color=MISS, lw=1.6, marker="X", ms=9, mec="white", label="thief missed (✕ last place inside)"),
               Line2D([], [], color=INK, marker="o", mfc="none", ls="none", ms=12, mew=1.8, label="false alarm (same man reported twice)"),
               Line2D([], [], color=OK, marker="o", ls="none", ms=5, alpha=0.6, label="thermal detection of a reported thief"),
               Line2D([], [], color=MISS, marker="o", ls="none", ms=5, alpha=0.8, label="thermal detection of a missed thief"),
               Line2D([], [], color=OTHER, marker="o", ls="none", ms=5, label="detection of anything else (dog, clutter)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=10, frameon=False, bbox_to_anchor=(0.5, 0.005), columnspacing=2.4)
    fig.suptitle("v233 vs v228 on the same crew nights: moving line and thermal detections", x=0.035, y=0.985, ha="left", fontsize=17, color=INK)
    fig.text(0.035, 0.952, "Dev-screen flights (same seed = same park, same thieves). Numbers name the thieves. In the zooms, each dot is one thermal "
             "person detection (score ≥ 0.5) placed on the ground, coloured by who it truly was.\nv233 changes only crew nights: after the "
             "first report it moves its station to 50 m from the crew (black diamonds) and keeps the crew in the picture.",
             ha="left", fontsize=11, color=INK2, linespacing=1.4)
    fig.savefig(out + ".png", bbox_inches="tight", pad_inches=0.25)
    print("wrote", out + ".png")
    plt.close(fig)

# ------------------------------------------------------------------ animation of v233 on one night: full park + zoom on the crew
if MODE in ("gif", "frames"):
    night = next(n for n in NIGHTS if n["key"] == ONLY)
    Q = prep(night, ARMS[1])
    zlo, zhi = zoom_box([prep(night, ARMS[0]), Q])
    T, D, nf, seg = Q["T"], Q["D"], Q["nf"], Q["seg"]
    fig2 = plt.figure(figsize=(12.6, 8.6), dpi=80)
    g2 = fig2.add_gridspec(2, 2, width_ratios=[0.72, 1.0], height_ratios=[1.0, 0.055], hspace=0.16, wspace=0.10,
                           left=0.06, right=0.985, top=0.865, bottom=0.075)
    axm = fig2.add_subplot(g2[0, 0]); background(axm, Q); axm.set_ylabel("north of dock (m)", fontsize=9, color=INK2)
    axz = fig2.add_subplot(g2[0, 1]); background(axz, Q); axz.set_xlim(zlo[0], zhi[0]); axz.set_ylim(zlo[1], zhi[1])
    axm.add_patch(plt.Rectangle(zlo, *(zhi - zlo), facecolor="none", edgecolor=INK, lw=1.0, ls=(0, (4, 2)), zorder=13))
    axm.set_title("whole park", loc="left", fontsize=10.5, color=INK2)
    axz.set_title("zoom on the crew (dashed box)", loc="left", fontsize=10.5, color=INK2)
    sx = fig2.add_subplot(g2[1, :])
    end = float(T[-1])
    sx.imshow(np.linspace(0, end / T_MAX, 256)[None, :], extent=(0, end, 0, 1), aspect="auto", cmap=DRONE, vmin=0, vmax=1)
    for k, q in Q["rep"].items():
        sx.plot(q["t"], 0.5, marker="*", ms=12, color=OK, mec="white", mew=1.0, zorder=6)
    sx.set_xlim(0, T_MAX); sx.set_ylim(-0.1, 1.1); sx.set_yticks([]); sx.tick_params(labelsize=8, colors=INK2)
    sx.set_xlabel("seconds since the start of the patrol (★ reports)", fontsize=9, color=INK2)
    for s_ in ("left", "right", "top"):
        sx.spines[s_].set_visible(False)
    cursor, = sx.plot([0, 0], [-0.1, 1.1], color=INK, lw=2.0, zorder=8)
    fig2.text(0.06, 0.958, f"v233 night patrol, night {night['key']}: {night['title'].split(' (')[0].lower()}", fontsize=14, color=INK)
    clock = fig2.text(0.06, 0.922, "", fontsize=11, color=INK2)

    def layer(ax, big):
        L = dict(ax=ax)
        L["view"] = Polygon([[0, 0]], closed=True, facecolor="#9c9c9c", edgecolor="none", alpha=0.22, zorder=3); ax.add_patch(L["view"])
        L["trail"] = LineCollection([], cmap=DRONE, linewidths=2.0, zorder=4); L["trail"].set_clim(0, T_MAX); ax.add_collection(L["trail"])
        L["dot"], = ax.plot([], [], marker="^", ms=12 if big else 9, color=INK, mec="white", mew=1.0, zorder=11)
        sz = 60 if big else 18
        L["det"] = [ax.scatter([], [], s=sz, facecolor="none", edgecolor=c, lw=1.8 if big else 1.2, zorder=9) for c in (OK, MISS, "#8a8a8a")]
        L["mdot"] = {k: ax.plot([], [], "o", ms=8 if big else 5, color=OK if k in Q["rep"] else MISS, mec="white", mew=1.0, zorder=8)[0]
                     for k, _ in Q["men"]}
        L["mtr"] = {k: ax.plot([], [], color=OK if k in Q["rep"] else MISS, lw=1.3, alpha=0.8, zorder=7)[0] for k, _ in Q["men"]}
        L["mlab"] = {k: ax.text(0, 0, "", fontsize=9.5, fontweight="bold", color=INK, path_effects=halo, zorder=12, clip_on=True)
                     for k, _ in Q["men"]} if big else {}
        L["stn"], = ax.plot([], [], marker="D", ms=9 if big else 6, mfc=INK, mec="white", mew=0.8, ls="none", zorder=10)
        L["star"] = {}
        L["sight"] = {}
        return L

    LM, LZ = layer(axm, False), layer(axz, True)
    events = axz.text(0.02, 0.98, "", transform=axz.transAxes, va="top", fontsize=9.6, color=INK, path_effects=halo, zorder=13, linespacing=1.35)
    axz.text(0.985, 0.012, "▲ drone   ◆ station   ● thieves (number = who)\n○ thermal detections at this moment:\n"
             "blue = reported thief, orange = missed thief, grey = other\ngrey fan: what the thermal camera sees",
             transform=axz.transAxes, ha="right", fontsize=8.6, color=INK2, path_effects=halo, zorder=13, linespacing=1.3)

    def draw(i):
        t = T[i]
        x = nf[max(0, i - 1)]
        d = Q["dets"]; cur = d[np.abs(d[:, 0] - x["t"]) < 0.26] if i >= 1 else d[:0]
        groups = [cur[np.isin(cur[:, 3], list(Q["rep"]))], cur[(cur[:, 3] >= 0) & ~np.isin(cur[:, 3], list(Q["rep"]))], cur[cur[:, 3] < 0]]
        sts = ([Q["ret"]["to"]] if Q["ret"] and Q["ret"]["t"] <= t else []) + [e["to"] for e in Q["near"] if e["t"] <= t]
        if i >= 1 and x["hag"] > 6.0:
            hd, lo, hi = math.radians(x["heading"]), -(x["tilt"] - HALF_V), -(x["tilt"] + HALF_V)
            near = x["hag"] / math.tan(math.radians(min(max(lo, 1.0), 89.0)))
            far = SEE_M if hi <= 0.5 else min(SEE_M, x["hag"] / math.tan(math.radians(hi)))
            a = np.radians(np.linspace(-HALF_H, HALF_H, 9)) + hd
            fan = np.vstack([np.c_[D[i, 0] + far * np.sin(a), D[i, 1] + far * np.cos(a)],
                             np.c_[D[i, 0] + near * np.sin(a[::-1]), D[i, 1] + near * np.cos(a[::-1])]])
        else:
            fan = [[0, 0]]
        for L in (LM, LZ):
            L["trail"].set_segments(seg[:i]); L["trail"].set_array(T[:i])
            L["dot"].set_data([D[i, 0]], [D[i, 1]]); L["view"].set_xy(fan)
            for sc, g in zip(L["det"], groups):
                sc.set_offsets(g[:, 1:3] if len(g) else np.zeros((0, 2)))
            L["stn"].set_data([p[0] for p in sts[-1:]], [p[1] for p in sts[-1:]])
            for k, M in Q["men"]:
                sel = M[M[:, 0] <= t]
                if len(sel):
                    L["mdot"][k].set_data([sel[-1, 1]], [sel[-1, 2]]); L["mtr"][k].set_data(sel[:, 1], sel[:, 2])
                    if k in L["mlab"]:
                        L["mlab"][k].set_position((sel[-1, 1] + 1.2, sel[-1, 2] + 1.2)); L["mlab"][k].set_text(str(k + 1))
                q = Q["rep"].get(k)
                if q and q["t"] <= t and k not in L["star"]:
                    L["star"][k] = L["ax"].plot(*q["who"]["xy"], marker="*", ms=18 if L is LZ else 12, color=OK, mec="white", mew=1.1, zorder=10)[0]
                if q and L is LZ and q["t"] <= t < q["t"] + 4.0:
                    if k not in L["sight"]:
                        L["sight"][k] = L["ax"].plot([q["drone"][0], q["who"]["xy"][0]], [q["drone"][1], q["who"]["xy"][1]], color=INK, lw=1.0,
                                                     ls=(0, (2, 2)), zorder=6)[0]
                    L["sight"][k].set_visible(True)
                elif k in L["sight"]:
                    L["sight"][k].set_visible(False)
        msg = []
        if Q["hole"] and Q["hole"]["t"] <= t:
            msg.append((Q["hole"]["t"], f"{Q['hole']['t']:.0f} s: men at the fence, the drone stands off"))
        if Q["near"] and Q["near"][0]["t"] <= t:
            msg.append((Q["near"][0]["t"], f"{Q['near'][0]['t']:.0f} s: station moves to 50 m from the crew"))
        for k, q in Q["rep"].items():
            if q["t"] <= t:
                msg.append((q["t"], f"{q['t']:.0f} s: thief {k + 1} reported from {np.hypot(*(np.array(q['drone']) - q['who']['xy'])):.0f} m"))
        for q in Q["bad"]:
            if q["t"] <= t:
                msg.append((q["t"], f"{q['t']:.0f} s: FALSE ALARM (a man reported twice)"))
        for e in Q["hold"]:
            if e["t"] <= t:
                msg.append((e["t"], f"{e['t']:.0f} s: " + ("holds for the crew" if e["what"] == "crew hold" else "hold ends")))
        stage = {"lighthouse": "watching", "loop": "loop round the park", "mop": "mop-up", "home": "flying home"}.get(x["stage"], x["stage"]) if i >= 1 else "take-off"
        clock.set_text(f"t = {t:.0f} s    stage: {stage}    thermal detections now: {len(groups[0])} reported thief, {len(groups[1])} missed thief, {len(groups[2])} other")
        events.set_text("\n".join(m for _, m in sorted(msg)[-7:]))
        cursor.set_xdata([t, t])
        return []

    if MODE == "frames":
        for t in (60, 130, 170, 230, 300):
            draw(int(np.argmin(np.abs(T - t))))
            fig2.savefig(f"{out}_{ONLY}_t{t:03d}.png")
        print("wrote stills for night", ONLY)
    else:
        frames = list(range(0, len(T), 2)) + [len(T) - 1] * 18
        anim = FuncAnimation(fig2, draw, frames=frames, interval=70)
        anim.save(f"{out}_{ONLY}.gif", writer=PillowWriter(fps=14))
        print("wrote", f"{out}_{ONLY}.gif")
    plt.close(fig2)
