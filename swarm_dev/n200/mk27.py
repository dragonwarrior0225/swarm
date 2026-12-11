"""night_src26 -> night_src27: crew fit and a quiet hole below the crew (both off by default).

  python3 n200/mk27.py n200/night_src26.py n200/night_src27.py

Measured 2026-12-08 on the crew-watch dev flights (v232, crews 2+, lighthouse after the first report): the inside men were
all in the thermal picture in 36 % of frames; in 45 % the men themselves spanned more than the picture's width seen from
the station (median 41 deg; the station stands 35-60 m off), in 10 % they would have fitted but the way in (ranked above
the reported men for up to 160 s) did not fit with them.

SP_N_CREW_FIT=1   with SP_N_CREW: when the crew (followed figures near it, reported men's last places, and the way in while
                  it is busy) spans more than SP_N_CREW_FOV - 2 deg from the station, the station backs off along the line
                  from the crew's middle until it fits, no further than SP_N_FIT_MAX m from the furthest of them (a short
                  man is still >= 20 px), inside the fence on a clear line; at most every SP_N_FIT_GAP s.
SP_N_CREW_HOLE=1  with SP_N_CREW: the way in is kept in the picture above the reported men only while busy (a figure
                  near it within SP_N_CREW_HOLE_S s), else after them.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_HEAD = int(os.environ.get("SP_N_HEAD", 0))''',
    '''N_CREW_FIT = _flag("SP_N_CREW_FIT", "0")                        # back off until the crew fits in the picture
N_FIT_MAX_M = float(os.environ.get("SP_N_FIT_MAX", 75.0))
N_FIT_GAP_S = float(os.environ.get("SP_N_FIT_GAP", 8.0))
N_CREW_HOLE = _flag("SP_N_CREW_HOLE", "0")                      # a quiet way in ranks after the reported men
N_CREW_HOLE_S = float(os.environ.get("SP_N_CREW_HOLE_S", 6.0))
N_HEAD = int(os.environ.get("SP_N_HEAD", 0))''')

rep('''        self.side_t = -1e9''',
    '''        self.side_t = -1e9
        self.fit_t = -1e9''')

rep('''        if self.hole is not None:
            pts.append((2, self.hole["in"]))
        for M in self.men:
            if M["tid"] is None and tf - M["t"] <= N_CREW_MEM_S:
                pts.append((4, M["xy"]))
        return pts''',
    '''        if self.hole is not None:
            quiet = N_CREW_HOLE and tf - self.hole["fresh"] > N_CREW_HOLE_S
            pts.append((3.5 if quiet else 2, self.hole["in"]))
        for M in self.men:
            if M["tid"] is None and tf - M["t"] <= N_CREW_MEM_S:
                pts.append((4, M["xy"]))
        return pts

    @staticmethod
    def _span_deg(e, P):
        """Degrees of view a set of ground points spans from e (the smallest arc holding all their bearings)."""
        if len(P) < 2:
            return 0.0
        bs = np.sort(np.degrees(np.arctan2(P[:, 0] - e[0], P[:, 1] - e[1])) % 360.0)
        gaps = np.diff(np.concatenate([bs, [bs[0] + 360.0]]))
        return float(360.0 - gaps.max())

    def _crew_fit(self, xy):
        """Back the station off along the line from the crew's middle until the crew fits in the picture."""
        tf = self.tf
        if self.anchor is None or tf - self.fit_t < N_FIT_GAP_S:
            return
        busy = self.hole is not None and tf - self.hole["fresh"] <= N_CREW_HOLE_S
        pts = [p for rank, p in self._crew_points() if rank in (1, 3, 4) or (rank == 2 and busy)]
        if len(pts) < 2:
            return
        P = np.asarray(pts, dtype=np.float64)
        want = N_CREW_FOV - 2.0
        s_now = self._span_deg(self.anchor, P)
        if s_now <= want:
            return
        mid = P.mean(axis=0)
        off = self.anchor - mid
        r0 = float(np.hypot(*off))
        if r0 < 5.0:
            return
        u = off / r0
        best = None
        R = r0 + 4.0
        while True:
            to = mid + u * R
            if float(np.max(np.hypot(*(P - to).T))) > N_FIT_MAX_M:
                break
            if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                break
            sp = self._span_deg(to, P)
            best = (R, to, sp)
            if sp <= want:
                break
            R += 3.0
        if best is None or best[2] > s_now - 3.0:
            return
        self.anchor = best[1]
        self.anchor_idx = None
        self.anchor_dir = 0
        self.fit_t = tf
        self.log.append(dict(t=round(tf, 1), what="crew fit", to=[round(float(v), 1) for v in best[1]], r=round(best[0], 1),
                             span=round(s_now), now=round(best[2])))''')

rep('''            if N_CREW_SIDE:
                self._crew_side(xy)''',
    '''            if N_CREW_SIDE:
                self._crew_side(xy)
            if N_CREW_FIT:
                self._crew_fit(xy)''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
