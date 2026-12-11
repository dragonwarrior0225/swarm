"""Precompute the 24 lane sweeps (12 headings x 2 directions) of the fixed park in world coordinates, joined round the
fence's bends, for the v123 wind-aware re-plan. Writes AGENT_DIR/sweeps.npz."""
import sys, math, time, importlib.util
import numpy as np
d = sys.argv[1]
spec = importlib.util.spec_from_file_location("A", f"{d}/drone_agent.py"); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
fence = np.load(f"{d}/park.npz")["corners"].astype(np.float64)
corners = A._inner_corners(fence)
known = {}
def clear(a, b):
    key = (*np.round(a, 3), *np.round(b, 3))
    if key not in known:
        known[key] = A._line_clear(fence, a, b)
    return known[key]
heads, signs, lens, starts, paths = [], [], [], [], []
t0 = time.time()
for heading in range(0, 180, 15):
    lanes = A._lanes(fence, heading)
    for route, sign in ((lanes, 1.0), (lanes[::-1], -1.0)):
        if not len(route):
            continue
        path, here = [np.asarray(route[0], dtype=np.float64)], np.asarray(route[0], dtype=np.float64)
        ok = True
        for point in route[1:]:
            if not clear(here, point):
                way = A._way_round(here, point, corners, clear)
                if way is None:
                    ok = False; break
                path += [np.asarray(w, dtype=np.float64) for w in way[:-1]]
            path.append(np.asarray(point, dtype=np.float64)); here = point
        if not ok:
            print("skip", heading, sign); continue
        path = np.array(path)
        L = float(np.hypot(*np.diff(path, axis=0).T).sum())
        heads.append(heading); signs.append(sign); lens.append(L); starts.append(len(np.concatenate(paths)) if paths else 0); paths.append(path)
        print(heading, sign, len(route), "->", len(path), "pts", round(L), "m", flush=True)
allp = np.concatenate(paths)
cn = np.array(corners, dtype=np.float64).reshape(-1, 2)
vis = np.array([[A._line_clear(fence, a, b) for b in cn] for a in cn], dtype=bool)
svis = np.array([[A._line_clear(fence, a, p[0]) for p in paths] for a in cn], dtype=bool)
np.savez(f"{d}/sweeps.npz", heading=np.array(heads, dtype=np.float64), sign=np.array(signs), length=np.array(lens),
         start=np.array(starts + [len(allp)], dtype=np.int64), path=allp, corners=cn, vis=vis, svis=svis)
print("saved", len(heads), "sweeps", allp.shape, f"{time.time()-t0:.1f}s")
