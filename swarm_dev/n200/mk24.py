"""night_src23 -> night_src24: sideways look at a crew whose men stay merged or held back (off by default).

  python3 n200/mk24.py n200/night_src23.py n200/night_src24.py

Research round 2026-12-08 (verification looks / viewpoint notes): two men 1-2 m apart along the line of sight overlap by
half or more in a low oblique picture; turning the view by 15-35 deg around the crew separates them, and circling at the
same range is the lowest-reaction way to get that new view (no closer to the men).

SP_N_CREW_SIDE=1  with SP_N_CREW: when an unreported man-like figure near the crew has been kept from a report as
                  merged ('mixed'), crowded, held back or waiting for SP_N_CS_WAIT s while in the picture, the
                  lighthouse station moves round the crew's middle by SP_N_CS_DEG at the same range (to the side
                  that turns the line of sight most across the crew's long axis, inside the fence on a clear line),
                  at most SP_N_CS_MAX times a flight, at least SP_N_CS_GAP s apart.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_CREW_SIDE = _flag("SP_N_CREW_SIDE", "0")                      # circle round a crew whose men stay merged or held
N_CS_WAIT_S = float(os.environ.get("SP_N_CS_WAIT", 8.0))
N_CS_DEG = float(os.environ.get("SP_N_CS_DEG", 35.0))
N_CS_MAX = int(os.environ.get("SP_N_CS_MAX", 2))
N_CS_GAP_S = float(os.environ.get("SP_N_CS_GAP", 25.0))
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''        self.crew_held = False        # the loop was held for the crew''',
    '''        self.crew_held = False        # the loop was held for the crew
        self.side_req = None          # since when a crew's figure is stuck (merged, crowded, held, waiting)
        self.side_n = 0
        self.side_t = -1e9''')

# note stuck figures near the crew
rep('''            o["why"] = why
''',
    '''            o["why"] = why
            if N_CREW_SIDE and N_CREW and self.men and self.stage == "lighthouse":
                if why in ("mixed", "crowded", "held", "wait"):
                    if tr.get("stuck") is None:
                        tr["stuck"] = tf
                    elif tf - tr["stuck"] >= N_CS_WAIT_S and self.side_req is None:
                        base = self._crew_base()
                        if float(np.min(np.hypot(*(base - o["xy"]).T))) <= N_CREW_R_M:
                            self.side_req = tf
                elif why is None:
                    tr["stuck"] = None
''')

rep('''    def _crew_station(self, xy):''',
    '''    def _crew_side(self, xy):
        """Move the lighthouse station round the crew's middle by N_CS_DEG at the same range."""
        tf = self.tf
        req, self.side_req = self.side_req, None
        if req is None or self.side_n >= N_CS_MAX or tf - self.side_t < N_CS_GAP_S or self.anchor is None:
            return
        pts = [tr["xy"] for tr in self.tracks if not tr["dead"] and tf - tr["t"] <= 4.0 and tr["sum_p"] > tr["sum_d"] and tr["best"] >= 0.5]
        base = self._crew_base()
        pts = [p for p in pts if float(np.min(np.hypot(*(base - p).T))) <= N_CREW_R_M]
        if not pts:
            return
        P = np.asarray(pts)
        mid = P.mean(axis=0)
        off = xy - mid
        r = float(np.hypot(*off))
        if r < 10.0:
            return
        axis = None
        if len(P) >= 2:
            w, v = np.linalg.eigh(np.cov((P - mid).T) + 1e-6 * np.eye(2))
            axis = v[:, int(np.argmax(w))]
        best = None
        for sgn in (1.0, -1.0):
            a = math.radians(N_CS_DEG) * sgn
            ca, sa = math.cos(a), math.sin(a)
            to = mid + np.array([ca * off[0] - sa * off[1], sa * off[0] + ca * off[1]])
            if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                continue
            los = (mid - to) / max(1e-6, float(np.hypot(*(mid - to))))
            across = 1.0 - abs(float(los @ axis)) if axis is not None else 0.5
            if best is None or across > best[0]:
                best = (across, to)
        if best is None:
            return
        self.anchor = best[1]
        self.anchor_idx = None
        self.anchor_dir = 0
        self.side_n += 1
        self.side_t = tf
        self.log.append(dict(t=round(tf, 1), what="crew side", to=[round(float(v), 1) for v in best[1]], r=round(r, 1), n=self.side_n))

    def _crew_station(self, xy):''')

rep('''        if self.stage == "lighthouse" and N_CREW and self.men:
            self._crew_station(xy)''',
    '''        if self.stage == "lighthouse" and N_CREW and self.men:
            self._crew_station(xy)
            if N_CREW_SIDE:
                self._crew_side(xy)''')

open(dst, "w").write(s)
print("wrote", dst, len(s))
