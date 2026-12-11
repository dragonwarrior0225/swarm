"""night_src8.py (v207) -> night_src9.py (v208): watch the way in from the side."""
s = open("n200/night_src8.py").read()

def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:70])
    s = s.replace(old, new)

# ---------------------------------------------------------------- constants
sub('''N_INSIDE_M = float(os.environ.get("SP_N_INSIDE", 1.0))         # inside the fence by this much, plus N_INSIDE_R per metre away
N_INSIDE_R = float(os.environ.get("SP_N_INSIDE_R", 0.008))
N_CAME_IN_M = float(os.environ.get("SP_N_CAME_IN", 2.0))         # a figure first seen at the fence line is inside once it has come this far in
''', '''N_INSIDE_M = float(os.environ.get("SP_N_INSIDE", 0.5))         # inside the fence by this much, wherever along the sight line he stands
# v208: a figure's place is sure to 0.2 m across the line of sight and only to a few metres along it (measured: p90
# 1.4 m, p99 5 m at any range). So inside and outside are judged on the whole stretch of the sight line he can stand
# on, and the way in is watched from the side, along the fence, where that stretch runs beside the fence, not over it.
N_ALONG_M = float(os.environ.get("SP_N_ALONG", 1.5))
N_ALONG_R = float(os.environ.get("SP_N_ALONG_R", 0.02))
N_SIDE_DEG = float(os.environ.get("SP_N_SIDE_DEG", 70.0))       # a view this far off the way in is as good as any
N_SIDE_COST = float(os.environ.get("SP_N_SIDE_COST", 0.3))      # degrees of view a metre of flying is worth
N_EAR_COST = float(os.environ.get("SP_N_EAR_COST", 40.0))       # passing within earshot once a man may be inside
N_SIDE_GATE_M, N_SIDE_GATE_R = 0.8, 0.006                       # a figure is followed this near across the sight line
''')
sub('''N_OUT_M, N_OUT_R = 1.2, 0.012                                   # clearly outside the fence
N_ENTRY_GAP_S = 2.5
''', '''N_OUT_M = float(os.environ.get("SP_N_OUT", 0.5))                # clearly outside the fence, wherever along the sight line
N_ENTRY_GAP_S = 1.6
''')
sub('''N_STATION_MAX_M = float(os.environ.get("SP_N_STATION_MAX", 80.0))  # watch a way in from no further than this''',
    '''N_STATION_MAX_M = float(os.environ.get("SP_N_STATION_MAX", 71.5))  # watch a way in from no further than this: a short man is 20 px''')

# ---------------------------------------------------------------- reset
sub('''        self.anchor_idx = None
        self.hold_used = 0.0''', '''        self.anchor_idx = None
        self.anchor_dir = 0
        self.hold_used = 0.0''')

# ---------------------------------------------------------------- station
a = s.index("    def _retreat(self, xy, men):")
b = s.index("    def _unsettled_ahead(self, xy):")
s = s[:a] + '''    def _fence_dir(self, xy):
        """The fence line nearest a place: the point on it and the unit direction into the park there."""
        f = self.fence
        best = None
        for p, q in zip(f, np.roll(f, -1, axis=0)):
            pq = q - p
            u = min(1.0, max(0.0, float((xy - p) @ pq) / max(1e-9, float(pq @ pq))))
            at = p + pq * u
            d = float(np.hypot(*(at - xy)))
            if best is None or d < best[0]:
                best = (d, at, pq / max(1e-9, float(np.hypot(*pq))))
        _d, at, along = best
        inward = np.array([-along[1], along[0]])
        if float(self.L._inside_by(at + inward * 3.0)) < 0.0:
            inward = -inward
        return at, inward

    def _retreat(self, xy, men):
        """Men at the fence: watch their way in from where they cannot hear the drone, near enough for a man to be
        reported, and from the side: looking along the fence, a man's place across the fence line is sure to a few
        decimetres and the men of a crew come through apart in the picture. Men still outside hear nothing, so the
        way there may pass them, straight if that stays inside the fence, else along the loop; once the first man may
        be through, a way that passes within earshot costs."""
        safe = self._safe_ground_m()
        H = np.asarray(men[0], dtype=np.float64)
        _at, inward = self._fence_dir(H)
        ring = self.ring
        n = len(ring)
        k0 = int(np.argmin(np.hypot(*(ring - xy).T)))
        gap = np.hypot(*(ring - H).T)
        t_free = max(17.0, self.hole["t0"] + 8.0) if self.hole is not None else 17.0

        def worth(p, g, route):
            los = H - p
            los = los / max(1e-6, float(np.hypot(*los)))
            ang = math.degrees(math.acos(min(1.0, abs(float(los @ inward)))))
            d = np.hypot(*np.diff(route, axis=0).T) if len(route) > 1 else np.zeros(0)
            cost = float(d.sum())
            u = min(ang, N_SIDE_DEG) - N_SIDE_COST * cost - 1.0 * max(0.0, g - 64.0)
            if len(route) > 1:
                near = np.flatnonzero(np.hypot(*(route - H).T) < safe - 1.0)
                if len(near) and self.tf + float(d[:near[-1]].sum()) / MAX_HORIZONTAL_MPS > t_free:
                    u -= N_EAR_COST
            return u, ang, cost

        here = float(np.hypot(*(xy - H)))
        best = None
        if safe + 1.0 <= here <= N_STATION_MAX_M:
            u, ang, cost = worth(xy, here, xy[None])
            best = (u, None, None, 0, ang, cost)
        for k in np.flatnonzero((gap >= safe + 1.5) & (gap <= N_STATION_MAX_M - 1.5)):
            k = int(k)
            fwd = (k - k0) % n
            routes = []
            if _line_clear(self.fence, xy, ring[k]):
                m = max(2, int(float(np.hypot(*(ring[k] - xy))) / 3.0) + 1)
                routes.append((None, 0, np.linspace(xy, ring[k], m)))
            routes.append((k, 1, np.vstack([xy[None], ring[[(k0 + i) % n for i in range(fwd + 1)]]])))
            routes.append((k, -1, np.vstack([xy[None], ring[[(k0 - i) % n for i in range(n - fwd + 1)]]])))
            for idx, way, route in routes:
                u, ang, cost = worth(ring[k], float(gap[k]), route)
                if cost <= N_STATION_GO_M and (best is None or u > best[0]):
                    best = (u, k, idx, way, ang, cost)
        if best is None or best[1] is None:
            if best is not None:
                self.log.append(dict(t=round(self.tf, 1), what="stay", gap=round(here, 1), angle=round(best[4])))
            return
        self.anchor = ring[best[1]].copy()
        self.anchor_idx = best[2]
        self.anchor_dir = best[3]
        self.log.append(dict(t=round(self.tf, 1), what="retreat", to=[round(float(v), 1) for v in self.anchor], near=round(here, 1),
                             go=round(best[5], 1), straight=best[2] is None, gap=round(float(gap[best[1]]), 1),
                             angle=round(best[4]), way=best[3]))

''' + s[b:]

sub('''                    fwd = (self.anchor_idx - k) % n
                    step = 1 if fwd <= n - fwd else -1
                    if min(fwd, n - fwd) > 2:''', '''                    fwd = (self.anchor_idx - k) % n
                    step = self.anchor_dir if self.anchor_dir else (1 if fwd <= n - fwd else -1)
                    if 2 < (fwd if step > 0 else n - fwd) < n - 4:''')

# ---------------------------------------------------------------- the sight line's stretch
sub('''            inb = float(L._inside_by(xy))
            lo = hi = inb
            if c == 0:''', '''            inb = float(L._inside_by(xy))
            g = xy - pose.eye[:2]
            rg = float(np.hypot(*g))
            g = g / max(1e-6, rg)
            dl = N_ALONG_M + N_ALONG_R * rg
            ends = (inb, float(L._inside_by(xy - g * dl)), float(L._inside_by(xy + g * dl)))
            lo, hi = min(ends), max(ends)
            if c == 0:''')
sub('''                    lo, hi = min(inb, fin), max(inb, fin)
''', '''                    lo, hi = min(lo, fin), max(hi, fin)
''')
sub('''                             tr=None, other=0.0, hm=hm, inb=inb, in_lo=lo, in_hi=hi, why=None))''',
    '''                             tr=None, other=0.0, hm=hm, inb=inb, in_lo=lo, in_hi=hi, why=None, g=g))''')
sub('''                                                round(o["hm"], 2), round(o["inb"], 1)] for o in kept]))''',
    '''                                                round(o["hm"], 2), round(o["inb"], 1), round(o["in_lo"], 1), round(o["in_hi"], 1)] for o in kept]))''')

# ---------------------------------------------------------------- following: near across the sight line, loose along it
sub('''                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                d = float(np.hypot(*(o["xy"] - at)))
                if d <= gate:
                    pairs.append((d, i, k))''', '''                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                e = o["xy"] - at
                al = abs(float(e @ o["g"]))
                ac = abs(float(e[0] * o["g"][1] - e[1] * o["g"][0]))
                if al <= gate and ac <= N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + N_GATE_V * dt:
                    pairs.append((math.hypot(ac / (0.3 + 0.004 * o["r"]), al / (1.0 + 0.015 * o["r"])), i, k))''')
sub('''            if dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt:
                tr["entry"] = False                 # not followed without a break: no longer known to have come in''',
    '''            e = o["xy"] - tr["xy"]
            if (dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt
                    or abs(float(e[0] * o["g"][1] - e[1] * o["g"][0])) > N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + 2.2 * dt):
                tr["entry"] = False                 # not followed without a break: no longer known to have come in''')
sub('''                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, in_min=o["in_hi"])''',
    '''                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, rec=[], lo_now=-9.0, lo_prev=-9.0)''')
sub('''        if p >= 0.4 and p > d and o["in_hi"] <= -(N_OUT_M + N_OUT_R * o["r"]):
            tr["out_n"] += 1
        tr["in_min"] = min(tr["in_min"], o["in_hi"])
''', '''        if p >= 0.4 and p > d and o["in_hi"] <= -N_OUT_M:
            tr["out_n"] += 1
        tr["rec"].append((p, d))
        del tr["rec"][:-6]
        tr["lo_prev"], tr["lo_now"] = tr["lo_now"], o["in_lo"]
''')

# ---------------------------------------------------------------- choosing
sub('''            elif tr["sum_d"] > N_DOG_SHARE * tr["sum_p"] or o["d"] > 0.1:
                why = "dog"''', '''            elif self._doglike(tr) or o["d"] > 0.1:
                why = "dog"''')
sub('''            elif o["in_lo"] < N_INSIDE_M + N_INSIDE_R * o["r"] or (tr["in_min"] < 1.5 and o["in_lo"] - tr["in_min"] < N_CAME_IN_M):
                why = "fence"''', '''            elif o["in_lo"] < N_INSIDE_M or tr["lo_prev"] < 0.0:
                why = "fence"                       # not surely inside, on this frame and the one before''')
sub('''    def _choose(self, seen, tf, hag):''', '''    @staticmethod
    def _doglike(tr):
        """Too often found a dog. A figure followed in from outside the fence is judged on its last few frames only:
        a man waiting his turn outside crouches, and a crouching man is often taken for a dog."""
        if tr["entry"] and tr["out_n"] >= 2:
            return sum(d for _p, d in tr["rec"]) > N_DOG_SHARE * sum(p for p, _d in tr["rec"])
        return tr["sum_d"] > N_DOG_SHARE * tr["sum_p"]

    def _choose(self, seen, tf, hag):''')
sub("# ================================================================================================ v200: the night patrol",
    "# ================================================================================================ v208: the night patrol")
open("n200/night_src9.py", "w").write(s)
print("ok", len(s.splitlines()))
