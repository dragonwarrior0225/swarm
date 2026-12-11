"""Mop-up check on instrumented flights (dbg/collect202_cov.py with a SP_N_MOP=1 agent):   python3 dbg/an1207/cov_check.py DIR [DIR ...]
Per flight: true coverage when the loop ended and at landing, what the mop-up added, when it landed, and how well the agent's
own book of searched cells agrees with the simulator's (a cell the agent calls searched must be searched)."""
import glob, json, sys
import numpy as np
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d + "/*_cov.npz")):
        z = np.load(f, allow_pickle=True)
        cells, first, path, stage = z["cells"], z["first"], z["path"], z["stage"]
        r = json.load(open(f.replace("_cov.npz", ".json")))
        t_mop = next((p[0] for p, s in zip(path, stage) if s == "mop"), None)
        t_home = next((p[0] for p, s in zip(path, stage) if s == "home"), None)
        t_loop = next((p[0] for p, s in zip(path, stage) if s == "loop"), None)
        t_end = t_mop if t_mop is not None else t_home
        done = first >= 0
        at_loop_end = float(((first >= 0) & (first <= (t_end or 1e9))).mean())
        line = (f"{f.split('/')[-1][:10]} thieves {r['threats']} verdicts {r['verdicts']} | coverage at loop end {at_loop_end:.4f} -> landed {r['coverage']:.4f}"
                f" (+{r['coverage'] - at_loop_end:.4f}) | loop {t_loop}, mop {t_mop}, home {t_home}, last path point {path[-1][0]:.0f} s, end {r['end']} landed {r['landed']} score {r['score']}")
        if "acells" in z.files:
            ac, av = z["acells"], z["acov"]
            # each true cell: the agent's nearest cell
            dd = np.hypot(cells[:, None, 0] - ac[None, :, 0], cells[:, None, 1] - ac[None, :, 1])
            j = dd.argmin(axis=1); near = dd.min(axis=1) <= 1.6
            a = av[j]
            line += (f"\n      agent book: cells {len(ac)} (true {len(cells)}), agent searched {av.mean():.4f}; of true cells with an agent cell beside ({near.mean():.3f}):"
                     f" agent says searched but not {int((a & ~done & near).sum())}, agent says unsearched but searched {int((~a & done & near).sum())}, both unsearched {int((~a & ~done & near).sum())}")
        mops = [e for e in (r.get("nlog") or []) if isinstance(e, dict) and str(e.get("what", "")).startswith("mop")]
        line += "\n      mop log: " + "; ".join(f"{e['t']} {e['what']} " + " ".join(f"{k}={v}" for k, v in e.items() if k not in ("t", "what")) for e in mops)
        miss = cells[~done]
        if len(miss):
            g = {}
            for c in miss:
                k = (round(float(c[0]) / 20) * 20, round(float(c[1]) / 20) * 20); g[k] = g.get(k, 0) + 1
            line += f"\n      still unsearched {len(miss)}: by 20 m square {dict(sorted(g.items(), key=lambda kv: -kv[1])[:8])}"
        print(line)
