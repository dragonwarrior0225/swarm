"""Summarise geometry-probe runs (dbg/collect_probe.py): for every thief, was he shown well enough before he heard the
drone, only after, or never.
  python dbg/probe_summ.py DIR [MIN_NARROW_PX] [MIN_BOX_H_PX] [MIN_FRAMES] [MAX_DIST_M]"""
import collections, glob, json, os, sys
D = sys.argv[1]
NARROW = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
BOXH = float(sys.argv[3]) if len(sys.argv) > 3 else 14.0
KMIN = int(sys.argv[4]) if len(sys.argv) > 4 else 2
DMAX = float(sys.argv[5]) if len(sys.argv) > 5 else 999.0
seeds = []; men = []
for f in sorted(glob.glob(os.path.join(D, "*.json"))):
    try:
        r = json.load(open(f))
    except Exception:
        continue
    seeds.append(r)
    for n, rows in enumerate(r["rows"]):
        info = r["men"][n]
        ins = [x for x in rows if x[10]]
        good = [x for x in ins if x[2] and x[3] >= NARROW and x[5] >= BOXH and x[1] <= DMAX]
        heard = [x for x in ins if x[7]]
        t_h = heard[0][0] if heard else None
        before = [x for x in good if t_h is None or x[0] < t_h]
        after = [x for x in good if t_h is not None and x[0] >= t_h]
        upright_after = [x for x in after if x[8] != "hide"]
        cls = "A seen before hearing" if len(before) >= KMIN else "B seen only after hearing" if len(good) >= KMIN else "C never seen well"
        left = bool(rows) and rows[-1][0] < r["t_end"] - 1.0
        men.append(dict(seed=r["seed"], n=n, night=r["night"], wind=r["wind"], crew=r["threats"], cls=cls, reaction=info["reaction"], bolts=info["bolts"],
                        role=info["role"], t_h=t_h, n_before=len(before), n_after=len(after), n_upright_after=len(upright_after), left=left,
                        t_first=good[0][0] if good else None, d_first=good[0][1] if good else None, hear_m=info["hear_m"],
                        d_hear=heard[0][1] if heard else None, ever_inside=bool(ins), in_fov=sum(1 for x in ins if x[2]),
                        reacted=sorted({x[8] for x in ins if x[8]})))
theft = [r for r in seeds if r["threats"]]
print(f"{D}: seeds {len(seeds)} (theft {len(theft)}), men {len(men)}; good view = narrow >= {NARROW} px, box height >= {BOXH} px, >= {KMIN} frames, <= {DMAX} m")
ends = collections.Counter(r["end"] for r in seeds)
cov = sorted(r["coverage"] for r in seeds)
if seeds:
    print("  ends", dict(ends), "| landed", sum(r["landed"] for r in seeds), "| t_end max", max(r["t_end"] for r in seeds), "median", sorted(r["t_end"] for r in seeds)[len(seeds) // 2],
          "| coverage min", cov[0], "p10", cov[len(cov) // 10], "median", cov[len(cov) // 2], "| route m", sorted({r["route_m"] for r in seeds})[:3], "| cpu_s median", sorted(r["cpu_s"] for r in seeds)[len(seeds) // 2])
def table(sel, label):
    if not sel:
        return
    c = collections.Counter(m["cls"] for m in sel)
    n = len(sel)
    print(f"  {label}: men {n} | " + " | ".join(f"{k}: {c[k]} ({100 * c[k] / n:.1f}%)" for k in sorted(c)))
for night in (False, True):
    sel = [m for m in men if m["night"] == night and m["ever_inside"]]
    table(sel, "NIGHT" if night else "DAY")
    for w in ("none", "light", "strong"):
        table([m for m in sel if m["wind"] == w], f"   wind {w}")
    for k in ("work_on", "freeze", "hide", "run"):
        table([m for m in sel if m["reaction"] == k], f"   reaction {k}")
    b = [m for m in sel if m["cls"].startswith("B")]
    if b:
        print("   B men: runners", sum(1 for m in b if m["reaction"] == "run"), "of them bolters", sum(1 for m in b if m["bolts"]),
              "| left the park", sum(1 for m in b if m["left"]), "| with >= 2 upright good frames after hearing", sum(1 for m in b if m["n_upright_after"] >= 2))
    cmen = [m for m in sel if m["cls"].startswith("C")]
    for m in cmen[:12]:
        print("   C:", {k: m[k] for k in ("seed", "n", "crew", "role", "reaction", "t_h", "in_fov", "left", "reacted")})
never = [m for m in men if not m["ever_inside"]]
print("  men never inside during the flight's frames:", len(never))
dh = sorted(m["d_first"] for m in men if m["d_first"] is not None)
if dh:
    print("  distance at the first good view: p10", dh[len(dh) // 10], "median", dh[len(dh) // 2], "p90", dh[9 * len(dh) // 10])
hh = sorted(m["d_hear"] for m in men if m["d_hear"] is not None)
if hh:
    print("  distance when first heard: p10", hh[len(hh) // 10], "median", hh[len(hh) // 2], "p90", hh[9 * len(hh) // 10], "| men who heard", len(hh), "of", len(men))
