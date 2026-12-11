"""Precompute the 48 lane sweeps of the fixed park for the v128 wind-aware plan: 12 lane headings x 2 progressions x 2
lane-direction flips (which end of each lane is flown first), joined round the fence's bends, in park coordinates.
Writes AGENT_DIR/sweeps.npz (heading, sign, flip, length, start, path, corners, vis, svis).
  python mk_sweeps2.py AGENT_DIR"""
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


def lanes2(heading_deg, flip):
    """A._lanes with the lane directions flipped when flip is 1 (the first lane flown from its far end)."""
    h = math.radians(heading_deg)
    along, across = np.array([math.sin(h), math.cos(h)]), np.array([math.cos(h), -math.sin(h)])
    lo, hi = (fence @ along).min(), (fence @ along).max()
    t = np.arange(lo, hi + A.SAMPLE_M, A.SAMPLE_M)
    low, high = (fence @ across).min(), (fence @ across).max()
    count = max(1, math.ceil((high - low) / A.LANE_SPACING_M))
    waypoints = []
    for k, c in enumerate(low + (np.arange(count) + 0.5) * (high - low) / count):
        points = c * across + t[:, None] * along
        keep = np.concatenate([[False], A._clear(fence, points, A.FENCE_INSET_M), [False]])
        starts, ends = np.flatnonzero(keep[1:] & ~keep[:-1]), np.flatnonzero(~keep[1:] & keep[:-1]) - 1
        runs = [(points[s], points[e]) for s, e in zip(starts, ends) if e > s]
        if (k % 2) != flip:
            runs = [(e, s) for s, e in reversed(runs)]
        waypoints += [p for run in runs for p in run]
    return np.array(waypoints).reshape(-1, 2)


# flip 0 must reproduce A._lanes exactly
for hd in range(0, 180, 15):
    assert np.allclose(lanes2(hd, 0), A._lanes(fence, hd)), hd
heads, signs, flips, lens, starts, paths = [], [], [], [], [], []
t0 = time.time()
for heading in range(0, 180, 15):
    for flip in (0, 1):
        lanes = lanes2(heading, flip)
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
                print("skip", heading, flip, sign); continue
            path = np.array(path)
            L = float(np.hypot(*np.diff(path, axis=0).T).sum())
            heads.append(heading); signs.append(sign); flips.append(flip); lens.append(L)
            starts.append(sum(len(p) for p in paths)); paths.append(path)
            print(heading, flip, sign, len(route), "->", len(path), "pts", round(L), "m", "start", np.round(path[0], 1), "end", np.round(path[-1], 1), flush=True)
allp = np.concatenate(paths)
cn = np.array(corners, dtype=np.float64).reshape(-1, 2)
vis = np.array([[A._line_clear(fence, a, b) for b in cn] for a in cn], dtype=bool)
svis = np.array([[A._line_clear(fence, a, p[0]) for p in paths] for a in cn], dtype=bool)
np.savez(f"{d}/sweeps.npz", heading=np.array(heads, dtype=np.float64), sign=np.array(signs), flip=np.array(flips, dtype=np.int64),
         length=np.array(lens), start=np.array(starts + [len(allp)], dtype=np.int64), path=allp, corners=cn, vis=vis, svis=svis)
print("saved", len(heads), "sweeps", allp.shape, f"{time.time()-t0:.1f}s")
