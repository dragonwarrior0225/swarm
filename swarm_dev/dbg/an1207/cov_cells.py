"""Which coverage cells does the stand-off night patrol leave unsearched?   python3 dbg/an1207/cov_cells.py DIR
Reads the *_cov.npz files written by dbg/collect202_cov.py: cells (metres from the dock), the patrol second each was first
searched (-1 never), and the drone's path with its stage."""
import glob, json, sys, collections
import numpy as np
d = sys.argv[1] if len(sys.argv) > 1 else "/root/swarm_dev/c40/cov223"
allmiss = []
for f in sorted(glob.glob(d + "/*_cov.npz")):
    z = np.load(f, allow_pickle=True)
    cells, first, path, stage = z["cells"], z["first"], z["path"], z["stage"]
    r = json.load(open(f.replace("_cov.npz", ".json")))
    t_loop = next((p[0] for p, s in zip(path, stage) if s == "loop"), None)
    t_home = next((p[0] for p, s in zip(path, stage) if s == "home"), None)
    done = first >= 0
    by = collections.Counter()
    for t in first[done]:
        by["lighthouse" if (t_loop is None or t < t_loop) else ("loop" if (t_home is None or t < t_home) else "home")] += 1
    miss = cells[~done]
    # nearest the drone's path came to each unsearched cell (ground distance), and when
    pm = path[:, 1:3]
    dist = np.hypot(miss[:, None, 0] - pm[None, :, 0], miss[:, None, 1] - pm[None, :, 1]) if len(miss) else np.zeros((0, len(pm)))
    near = dist.min(axis=1) if len(miss) else np.zeros(0)
    print(f"{f.split('/')[-1][:12]} threats {r['threats']} coverage {r['coverage']:.4f} cells {len(cells)} | searched in lighthouse {by['lighthouse']} loop {by['loop']} home {by['home']} | never {len(miss)}"
          f" | loop from {t_loop} s, home from {t_home} s, landed {path[-1][0]:.0f} s | unsearched cells: nearest path point median {np.median(near) if len(near) else 0:.0f} m (min {near.min() if len(near) else 0:.0f}, max {near.max() if len(near) else 0:.0f})")
    for c in miss: allmiss.append((round(float(c[0]) / 10) * 10, round(float(c[1]) / 10) * 10))
    if len(miss):
        # clusters of unsearched cells on a 10 m grid
        g = collections.Counter((round(float(c[0]) / 10) * 10, round(float(c[1]) / 10) * 10) for c in miss)
        print("     unsearched by 10 m square (x east, y north of the dock: count):", dict(sorted(g.items(), key=lambda kv: -kv[1])[:14]))
print("ALL flights, unsearched cells by 10 m square:", dict(sorted(collections.Counter(allmiss).items(), key=lambda kv: -kv[1])[:24]))
