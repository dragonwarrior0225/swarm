"""v246-style baked agent -> + crew sweep (SP_N_SWEEP, on by default).

  python3 n200/mk33.py SRC_AGENT_PY DST_AGENT_PY

Why (2026-12-09, v246 flights on the d9 + d9b dev nights): after the first report of a crew, the lighthouse holds the
camera on one window that fits as many crew points as N_CREW_FOV allows. In 49 % of those frames the inside reported men
span more than the picture (crews 2: 37 %, 5: 66 %), so the men left outside stay unseen for a long time (held frames of
missed men: the explaining reported man unseen 96 s median). Unseen reported men explain every new figure within walking
reach -> 'held'; when they reappear, their figures join the wrong tracks -> 'taken' / repeats. Relaxing the hold by
distance does not work (92 % of held figures ARE reported men, at every distance).

The sweep: when the crew points do not fit and nothing urgent is in the picture (no figure being looked at, no fresh
unreported figure), the camera alternates between the main window (N_SWEEP_A s) and a second window that fits the
points left out (N_SWEEP_B s), so every reported man is seen again every few seconds.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


rep('''N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR",''', '''N_SWEEP = _flag("SP_N_SWEEP", "1")                               # a crew wider than the picture: swing between two windows
N_SWEEP_A = float(os.environ.get("SP_N_SWEEP_A", 2.0))          # ... seconds on the main window
N_SWEEP_B = float(os.environ.get("SP_N_SWEEP_B", 1.0))          # ... seconds on the window of the points left out
N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR",''')

rep('''    def _crew_aim(self, xy, pts):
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
''', '''    @staticmethod
    def _fit_window(xy, pts):
        """The window (middle bearing, median distance) that keeps as many of the points as fit, the most needed first,
        and the points left out."""
        width = math.radians(N_CREW_FOV)
        lo = hi = None
        ds, out = [], []
        for rank, p in pts:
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
            else:
                out.append((rank, p))
        if lo is None:
            return None, out
        return (0.5 * (lo + hi), float(np.median(ds))), out

    def _crew_aim(self, xy, pts):
        """A ground point to aim at that keeps as many of the points in the picture as fit, the most needed first;
        with the sweep, every few seconds a look at the points left out."""
        pts = sorted(pts, key=lambda q: q[0])
        win, out = self._fit_window(xy, pts)
        if win is None:
            return None
        if N_SWEEP and out and not any(rank <= 1 for rank, _p in pts):
            tf = self.tf
            if getattr(self, "sw_t0", None) is None or tf - self.sw_t0 > N_SWEEP_A + N_SWEEP_B + 2.0:
                self.sw_t0 = tf
            ph = (tf - self.sw_t0) % (N_SWEEP_A + N_SWEEP_B)
            if ph >= N_SWEEP_A:
                win2, _out2 = self._fit_window(xy, out)
                if win2 is not None:
                    if not getattr(self, "sw_on", False):
                        self.sw_on = True
                        self.sw_n = getattr(self, "sw_n", 0) + 1
                        if self.sw_n <= 3 or self.sw_n % 20 == 0:
                            self.log.append(dict(t=round(tf, 1), what="sweep", n=self.sw_n, left=len(out)))
                    win = win2
            else:
                self.sw_on = False
        else:
            self.sw_t0 = None
            self.sw_on = False
        mid, r = win
        return xy + r * np.array([math.sin(mid), math.cos(mid)])
''')
open(dst, "w").write(s)
print("ok", dst)
