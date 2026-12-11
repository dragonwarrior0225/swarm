"""v250 = v246 + by DAY only: stay docked (unheard) for the first DAY_TAKEOFF_S, then ONE sweep flown far end first so that
it ends by the dock (v170's switches, 2026-12-05, made day-only: docked, the ground sensor reads 0.5 m by day and 0.1 m at
night, so the day is known before take-off). Night behaviour is untouched.   python3 n200/mk34.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:60], s.count(old))
    s = s.replace(old, new)


rep("MAX_PASSES = 8\n", """MAX_PASSES = 8
DAY_TAKEOFF_S = float(os.environ.get("SP_DAY_TAKEOFF", 120.0))   # by day: stay docked (unheard) until this long into the patrol (0: at once)
DAY_PASSES = int(os.environ.get("SP_DAY_PASSES", 1))             # by day: sweeps flown at most
DAY_ROUTE_REV = _flag("SP_DAY_REV", "1")                         # by day: the sweep far end first, so that it ends by the dock
DOCK_DAY_M = 0.3                                                 # docked, the ground sensor reads 0.5 m by day, 0.1 m at night
PATROL_S = 390.0
PACE_MPS = float(os.environ.get("SP_PACE", 4.3))                 # the pace the rest of the sweep is planned at (stops for close-ups included)
PACE_SLACK_S = float(os.environ.get("SP_PACE_SLACK", 20.0))      # a stay by a reported man only with this much time in hand
""")
# the day known while docked, before the route is read
rep("""        state = np.asarray(observation["state"], dtype=np.float64)
        if self.route is None:
            self.route = self._read_route(observation.get("site_map"))
""", """        state = np.asarray(observation["state"], dtype=np.float64)
        if self.day_docked is None:
            self.day_docked = bool(int(round(state[PHASE])) == DOCKED and float(state[GROUND]) > DOCK_DAY_M
                                   and float(state[GROUND]) < 1.0)
        if self.route is None:
            self.route = self._read_route(observation.get("site_map"))
""")
rep("""        if phase == DOCKED:
            self._press(action, TAKE_OFF)
        elif phase == FLYING:
            self._fly(state, action)
        self._buttons(action, state)
""", """        if phase == DOCKED:
            if not (self.day_docked and PATROL_S - float(state[TIME_LEFT]) < DAY_TAKEOFF_S):
                self._press(action, TAKE_OFF)
        elif phase == FLYING:
            self._fly(state, action)
        self._buttons(action, state)
""")
rep("""            self.rects = np.zeros((0, 6))
        return plan_route(self.fence)
""", """            self.rects = np.zeros((0, 6))
        route = plan_route(self.fence)
        if DAY_ROUTE_REV and self.day_docked and len(route) > 1:
            rev = route[::-1].copy()
            if not _legs_clear(self.fence, rev):
                corners, known = _inner_corners(self.fence), {}

                def clear(a, b):
                    key = (*np.round(a, 3), *np.round(b, 3))
                    if key not in known:
                        known[key] = _line_clear(self.fence, a, b)
                    return known[key]
                rev = _joined(rev, corners, clear)
            if rev is not None and len(rev):
                route = np.asarray(rev, dtype=np.float64)
        return route

    def _day_slack_s(self, state):
        \"\"\"Time in hand: what is left, less the rest of the sweep at the planned pace and the way home from its end.\"\"\"
        if self.route is None or not len(self.route) or self.homing:
            return 0.0
        xy = np.asarray(state[POSITION], dtype=np.float64)
        rest = self.route[min(self.waypoint, len(self.route) - 1):]
        length = float(np.hypot(*(rest[0] - xy))) + float(np.hypot(*np.diff(rest, axis=0).T).sum())
        home = float(np.hypot(*rest[-1])) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
        return float(state[TIME_LEFT]) - length / PACE_MPS - home
""")
rep("""        done = (age > LINGER_S * 10 or (age > LINGER_MIN_S * 10 and not busy)
                or self.linger_total > LINGER_TOTAL_S * 10 or self.reports >= MAX_REPORTS
""", """        done = (age > LINGER_S * 10 or (age > LINGER_MIN_S * 10 and not busy)
                or (self.day_docked and DAY_PASSES <= 1 and self._day_slack_s(state) < PACE_SLACK_S)
                or self.linger_total > LINGER_TOTAL_S * 10 or self.reports >= MAX_REPORTS
""")
rep("""            if (self.waypoint >= len(self.route) and SECOND_PASS and self.second + 1 < MAX_PASSES
""", """            if (self.waypoint >= len(self.route) and SECOND_PASS
                    and self.second + 1 < (DAY_PASSES if self.day_docked else MAX_PASSES)
""")
# reset
import re
m = re.search(r"class LegacyController:.*?    def reset\(self\):\n", s, re.S)
assert m
s = s[:m.end()] + "        self.day_docked = None           # known from the first observation: docked by day\n" + s[m.end():]
rep('"""Swarm Sentinel agent v151', '"""Swarm Sentinel agent v250 (v246 + by day: docked for the first 120 s, then one sweep far end first) -- v151')
open(dst, "w").write(s)
print("ok", len(s))
