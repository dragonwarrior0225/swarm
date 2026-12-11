"""Turn v128/drone_agent.py (a copy of v126) into v128: the first sweep and a PERPENDICULAR cross sweep are planned as a
pair once the wind's direction is read, the cross sweep progressing upwind; readings count from take-off."""
import sys
p = sys.argv[1]
s = open(p).read()


def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


sub('''# v126 (= v124 with the wind's direction from the mean of all readings, first-sweep weight -200)
''', '''# v128 (= v126, but the cross sweep is PERPENDICULAR to the first, as in v100). v126 swept the same lanes back, so the
# ground where the first sweep began waited ~6 minutes for its second look and men who came after the first pass and
# left before the last were never framed (3 of 70 seeds). v128 plans the pair at once, as soon as the wind's sector is
# read after take-off: of the 48 surveyed sweeps (12 lane headings, both progressions, either end of the lanes first)
# the first sweep and a cross sweep whose lanes are at least WIND_TURN_MIN off its own, minimising
#   way to the first + first + way from its end to the cross's start + cross + turn cost + WIND_ROUTE2_K x (cross
#   progression . wind),
# so the cross sweep (the late part of the patrol, where most men are lost) moves upwind and the men still ahead of it
# hear the drone at x0.75; the first sweep's lanes then lie along the wind. Still air (no reading): v100 exactly.
# v126 (= v124 with the wind's direction from the mean of all readings, first-sweep weight -200)
''')
sub('''WIND_ROUTE_K = float(os.environ.get("SP_WROUTE_K", -200.0))
WIND_ROUTE_N = int(os.environ.get("SP_WROUTE_N", 80))       # decisions airborne before the sector is trusted
WIND_ROUTE_MPS = float(os.environ.get("SP_WROUTE_MPS", 0.2))  # mean estimate (over the readings so far) under this: no direction
WIND_ROUTE_READS = 30                                          # decisions with a reading before the direction is trusted
''', '''WIND_ROUTE_K = float(os.environ.get("SP_WROUTE_K", 0.0))     # weight on the FIRST sweep's progression . wind (v126 -200)
WIND_ROUTE_N = int(os.environ.get("SP_WROUTE_N", 1))        # decisions in flight before the pair is planned
WIND_ROUTE_MPS = float(os.environ.get("SP_WROUTE_MPS", 0.2))  # mean estimate (over the readings so far) under this: no direction
WIND_ROUTE_READS = int(os.environ.get("SP_WROUTE_READS", 10))  # decisions with a reading (from take-off) before it is trusted
WIND_TURN_MIN = float(os.environ.get("SP_WTURN_MIN", 45.0))  # the cross sweep's lanes at least this far off the first's
WIND_TURN_COST = 35.0 / 45.0                                   # metres per degree short of square (v100: 20 at 60, 35 at 45)
''')
# readings from take-off on (the estimate is zero on the ground)
sub('''        if phase == FLYING and self.wind_est >= 0.05:''', '''        if phase != DOCKED and self.wind_est >= 0.05:''')
# reset: the planned cross sweep and the first sweep's lane heading
sub('''        self.wroute_done, self.wroute, self.wroute2 = False, None, None
''', '''        self.wroute_done, self.wroute, self.wroute2 = False, None, None
        self.wr_h1 = None
''')

# the pair planner replaces v126's first-sweep re-plan
start = s.index("    def _wind_route(self, xy):")
end = s.index("    def _wind_second(self, xy):")
s = s[:start] + '''    def _sweep_table(self, sw):
        """Per surveyed sweep, in the dock's frame: start, end, length, lane heading and progression . wind."""
        off = self.park.off
        st = sw["start"]
        starts = sw["path"][st[:-1]] - off
        ends = sw["path"][st[1:] - 1] - off
        h = np.radians(sw["heading"].astype(np.float64))
        across = np.stack([np.cos(h), -np.sin(h)], axis=1)
        return starts, ends, sw["length"].astype(np.float64), sw["heading"].astype(np.float64), sw["sign"].astype(np.float64), across

    @staticmethod
    def _turn(h1, h2):
        """Angle between lane headings (0-90 degrees) and its cost; inf where under WIND_TURN_MIN."""
        d = np.abs((np.asarray(h1, dtype=np.float64) - np.asarray(h2, dtype=np.float64) + 90.0) % 180.0 - 90.0)
        return np.where(d >= WIND_TURN_MIN - 1e-6, (90.0 - d) * WIND_TURN_COST, np.inf)

    def _to_sweep(self, xy, sw, k, path):
        """path, with the way to its start from xy round the park's bends when the straight leg leaves the fence."""
        if not hasattr(self, "leg_known"):
            self.leg_known = {}
        if self._clear_leg(xy, path[0]):
            return path
        cn = sw["corners"] - self.park.off
        for i in range(len(cn)):
            for j in range(len(cn)):
                self.leg_known[(*np.round(cn[i], 2), *np.round(cn[j], 2))] = bool(sw["vis"][i, j])
        p0 = np.round(path[0], 2)
        for i in range(len(cn)):
            c = np.round(cn[i], 2)
            self.leg_known[(*c, *p0)] = self.leg_known[(*p0, *c)] = bool(sw["svis"][i, k])
        way = _way_round(xy, path[0], list(cn), self._clear_leg)
        if way is None:
            return None
        return np.vstack([np.asarray(way[:-1], dtype=np.float64).reshape(-1, 2), path])

    def _wind_route(self, xy):
        """Once, right after take-off when the wind's sector is read: plan the first sweep and the cross sweep as a
        pair, the cross sweep perpendicular-ish and progressing upwind (see WIND_TURN_MIN, WIND_ROUTE2_K)."""
        if self.air_n < WIND_ROUTE_N:
            return
        b = self._wind_toward()
        if b is None:
            if self.air_n > WIND_ROUTE_N + 300:
                self.wroute_done = True       # still air (or no reading in 30 s): the sweep as planned
            return
        self.wroute_done = True
        sw = _sweeps()
        if sw is None or not self.park.ok or self.fence is None or self.route is None or not len(self.route):
            return
        xy = np.asarray(xy, dtype=np.float64)
        starts, ends, length, heads, sign, across = self._sweep_table(sw)
        ab = sign * (across @ b)
        first = np.hypot(*(starts - xy).T) + length + WIND_ROUTE_K * ab
        gap = np.hypot(ends[:, None, 0] - starts[None, :, 0], ends[:, None, 1] - starts[None, :, 1])
        cross = gap + length[None, :] + WIND_ROUTE2_K * ab[None, :] + self._turn(heads[:, None], heads[None, :])
        total = first[:, None] + cross
        k1, k2 = np.unravel_index(int(np.argmin(total)), total.shape)
        if not np.isfinite(total[k1, k2]):
            return
        path = sw["path"][sw["start"][k1]:sw["start"][k1 + 1]] - self.park.off
        path = self._to_sweep(xy, sw, int(k1), path)
        if path is None:
            return
        self.route, self.waypoint = path, 0
        self.wr_h1 = float(heads[k1])
        self.wroute = (float(heads[k1]), float(sign[k1]), int(sw["flip"][k1]) if "flip" in sw else -1,
                       round(float(np.hypot(*(starts[k1] - xy)) + length[k1])), round(float(ab[k1]), 2),
                       float(heads[k2]), float(sign[k2]), round(float(ab[k2]), 2), round(float(gap[k1, k2])),
                       self.wind_sector, round(self.n / 10.0, 1))

''' + s[end:]

# the cross sweep: perpendicular to the first sweep's lanes, progressing upwind
start = s.index("    def _wind_second(self, xy):")
end = s.index("    def _second_route(self, xy):")
s = s[:start] + '''    def _wind_second(self, xy, h1):
        """The cross sweep (the second): of the surveyed sweeps whose lanes are at least WIND_TURN_MIN off the first
        sweep's (h1), the one with the least way there + length + turn cost + WIND_ROUTE2_K x (progression . wind)."""
        sw = _sweeps()
        b = self._wind_toward()
        if sw is None or b is None or not self.park.ok:
            return None
        xy = np.asarray(xy, dtype=np.float64)
        starts, ends, length, heads, sign, across = self._sweep_table(sw)
        ab = sign * (across @ b)
        cost = np.hypot(*(starts - xy).T) + length + WIND_ROUTE2_K * ab + self._turn(h1, heads)
        k = int(np.argmin(cost))
        if not np.isfinite(cost[k]):
            return None
        path = sw["path"][sw["start"][k]:sw["start"][k + 1]] - self.park.off
        path = self._to_sweep(xy, sw, k, path)
        if path is None:
            return None
        self.wroute2 = (float(heads[k]), float(sign[k]), round(float(np.hypot(*(starts[k] - xy)) + length[k])),
                        round(float(ab[k]), 2), self.wind_sector, round(self.n / 10.0, 1))
        return path

''' + s[end:]

sub('''        if WIND_ROUTE2_K != 0.0 and self.second == 1 and (self.day is False or WIND_ROUTE_DAY):
            path = self._wind_second(xy)
            if path is not None and len(path):
                return path
        first = self.route
        legs = np.diff(first, axis=0) if len(first) > 1 else np.array([[0.0, 1.0]])
        d = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]
        options = []
        base = math.degrees(math.atan2(d[0], d[1]))
''', '''        first = self.route
        legs = np.diff(first, axis=0) if len(first) > 1 else np.array([[0.0, 1.0]])
        d = legs[int(np.argmax(np.hypot(legs[:, 0], legs[:, 1])))]
        options = []
        base = math.degrees(math.atan2(d[0], d[1]))
        if WIND_ROUTE2_K != 0.0 and self.second == 1 and (self.day is False or WIND_ROUTE_DAY):
            path = self._wind_second(xy, self.wr_h1 if self.wr_h1 is not None else base % 180.0)
            if path is not None and len(path):
                return path
''')
open(p, "w").write(s)
print("patched", p)
