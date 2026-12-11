"""night_src22 -> night_src23: crew watch (off by default).

  python3 n200/mk23.py n200/night_src22.py n200/night_src23.py

Why (fresh v223 flights, 2026-12-08, dbg/an1208/inframe.py): men of crews of 2+ who were never reported were in the
thermal picture in only 42 % of the lighthouse-stage frames after they came in (14 % at 20 px or more), against 75 % for
the men who were reported. The camera stays on the way in while the crew walks off to the tables, and after the way-in
watch ends the lighthouse turns, so a crew is in the picture an eighth of the time; the loop leaves at 228 s whatever
is left. Re-weighted to the simulator's crew mix, crews of 2+ make 95 % of the night mistakes left.

SP_N_CREW=1  once a man has been reported, the lighthouse keeps the crew in the picture: the figure looked at, the
             unreported figures near the crew (within SP_N_CREW_R m of the way in or of a reported man), the way in
             while it is watched, the reported men, and where reported men were last seen within SP_N_CREW_MEM s, in that
             order, as many as fit across SP_N_CREW_FOV degrees.
SP_N_CREW=2  the same, and the loop waits while an unreported man-like figure near the crew was seen in the last
             SP_N_CREW_OPEN s, as long as the time left keeps SP_N_CREW_SPARE s over the time home.
SP_N_CREW_NEAR=D (metres, 0 = off): with SP_N_CREW, the lighthouse station moves towards the crew when the crew's
             middle is more than D m away, to stand D m from it (never nearer than the hearing distance
             unless SP_N_CREW_NEAR_EAR=0).
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_CREW = int(os.environ.get("SP_N_CREW", 0))                   # 1: keep the crew in the picture; 2: and hold the loop for it
N_CREW_FOV = float(os.environ.get("SP_N_CREW_FOV", 38.0))       # degrees of the picture's width used for the crew
N_CREW_R_M = float(os.environ.get("SP_N_CREW_R", 45.0))         # a figure this near the way in or a reported man is the crew's
N_CREW_MEM_S = float(os.environ.get("SP_N_CREW_MEM", 60.0))     # a reported man's last place is kept in the picture this long
N_CREW_OPEN_S = float(os.environ.get("SP_N_CREW_OPEN", 20.0))   # an unreported figure seen this recently keeps the crew open
N_CREW_SPARE_S = float(os.environ.get("SP_N_CREW_SPARE", 12.0)) # the hold ends this many seconds before the time home
N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR", 0.0))    # stand this near the crew's middle (0 = keep the station)
N_CREW_NEAR_EAR = _flag("SP_N_CREW_NEAR_EAR", "1")              # ... but not within the hearing distance
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

# remember where the drone is, for the aim
rep('''    def _fly(self, state, action, t):
        xy = np.asarray(state[POSITION], dtype=np.float64)
        h = math.radians(float(state[HEADING]))
        left = float(state[TIME_LEFT])
        if self.stage == "lighthouse":''',
    '''    def _fly(self, state, action, t):
        xy = np.asarray(state[POSITION], dtype=np.float64)
        h = math.radians(float(state[HEADING]))
        left = float(state[TIME_LEFT])
        self.xy_now = xy
        if self.stage == "lighthouse" and N_CREW and self.men:
            self._crew_station(xy)
        if self.stage == "lighthouse":''')

rep('''            if t >= N_LOOP_T and not (busy and t < N_LOOP_LATEST):''',
    '''            hold = N_CREW >= 2 and t >= N_LOOP_T and self._crew_open(xy, left)
            if hold and not self.crew_held:
                self.crew_held = True
                self.log.append(dict(t=round(self.tf, 1), what="crew hold", men=len(self.men)))
            if t >= N_LOOP_T and not (busy and t < N_LOOP_LATEST) and not hold:
                if self.crew_held:
                    self.log.append(dict(t=round(self.tf, 1), what="crew hold end", men=len(self.men), left=round(left, 1)))''')

rep('''    def _aim_point(self):
        """Where the camera is held: on the way in while it is watched, else on the figure looked at."""
''',
    '''    def _aim_point(self):
        """Where the camera is held: on the way in while it is watched, else on the figure looked at."""
        if N_CREW and self.men and self.stage == "lighthouse" and getattr(self, "xy_now", None) is not None:
            pts = self._crew_points()
            if pts:
                return self._crew_aim(self.xy_now, pts)
''')

rep('''    def _track(self, tid):''',
    '''    def _crew_base(self):
        """The crew's places: the way in while it is watched, and where each reported man was last seen."""
        base = [M["xy"] for M in self.men]
        if self.hole is not None:
            base.append(self.hole["xy"])
        return np.asarray(base, dtype=np.float64)

    def _crew_points(self):
        """What the camera keeps in view while a crew is about, most needed first: (rank, ground point)."""
        tf = self.tf
        base = self._crew_base()
        pts = []
        if self.focus is not None:
            tr = self._track(self.focus["tid"])
            if tr is not None:
                pts.append((0, tr["xy"]))
        for tr in self.tracks:
            if tr["dead"] or tf - tr["t"] > 4.0 or tr["sum_p"] <= tr["sum_d"] or tr["best"] < 0.5:
                continue
            if float(np.min(np.hypot(*(base - tr["xy"]).T))) > N_CREW_R_M:
                continue
            pts.append((1 if not tr["reported"] else 3, tr["xy"]))
        if self.hole is not None:
            pts.append((2, self.hole["in"]))
        for M in self.men:
            if M["tid"] is None and tf - M["t"] <= N_CREW_MEM_S:
                pts.append((4, M["xy"]))
        return pts

    def _crew_aim(self, xy, pts):
        """A ground point to aim at that keeps as many of the points in the picture as fit, the most needed first."""
        pts = sorted(pts, key=lambda q: q[0])
        width = math.radians(N_CREW_FOV)
        lo = hi = None
        ds = []
        for _rank, p in pts:
            d = float(np.hypot(*(p - xy)))
            if d < 3.0:
                continue
            b = math.atan2(float(p[0] - xy[0]), float(p[1] - xy[1]))
            if lo is None:
                lo = hi = b
                ds.append(d)
                continue
            rel = (b - lo + math.pi) % (2 * math.pi) - math.pi
            new_lo, new_hi = min(0.0, rel), max(hi - lo, rel)
            if new_hi - new_lo <= width:
                lo, hi = lo + new_lo, lo + new_hi
                ds.append(d)
        if lo is None:
            return None
        mid = 0.5 * (lo + hi)
        r = float(np.median(ds))
        return xy + r * np.array([math.sin(mid), math.cos(mid)])

    def _crew_open(self, xy, left):
        """An unreported man-like figure near the crew seen lately, and time to wait for it."""
        if not self.men or left < self._home_s(xy) + N_CREW_SPARE_S:
            return False
        tf = self.tf
        base = self._crew_base()
        for tr in self.tracks:
            if tr["reported"] or tf - tr["t"] > N_CREW_OPEN_S or tr["sum_p"] <= tr["sum_d"] or tr["best"] < 0.6 or tr["hits"] < 3:
                continue
            if float(np.min(np.hypot(*(base - tr["xy"]).T))) <= N_CREW_R_M:
                return True
        return False

    def _crew_station(self, xy):
        """Move the lighthouse station towards the crew when its middle is further than N_CREW_NEAR_M."""
        if N_CREW_NEAR_M <= 0.0 or self.anchor is None:
            return
        tf = self.tf
        pts = [tr["xy"] for tr in self.tracks if not tr["dead"] and tf - tr["t"] <= 4.0 and tr["sum_p"] > tr["sum_d"] and tr["best"] >= 0.5]
        base = self._crew_base()
        pts = [p for p in pts if float(np.min(np.hypot(*(base - p).T))) <= N_CREW_R_M]
        if not pts:
            return
        mid = np.mean(np.asarray(pts), axis=0)
        gap = float(np.hypot(*(mid - self.anchor)))
        if gap <= N_CREW_NEAR_M + 3.0:
            return
        want = N_CREW_NEAR_M
        if N_CREW_NEAR_EAR:
            want = max(want, self._safe_ground_m() + 1.0)
        if gap <= want + 3.0:
            return
        to = mid + (self.anchor - mid) / gap * want
        if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
            return
        self.anchor = to
        self.anchor_idx = None
        self.anchor_dir = 0
        self.log.append(dict(t=round(tf, 1), what="crew near", to=[round(float(v), 1) for v in to], gap=round(gap, 1), want=round(want, 1)))

    def _track(self, tid):''')

rep('''        self.men = []                 # the ledger: one entry per man reported''',
    '''        self.men = []                 # the ledger: one entry per man reported
        self.crew_held = False        # the loop was held for the crew
        self.xy_now = None''')

open(dst, "w").write(s)
print("wrote", dst, len(s))
