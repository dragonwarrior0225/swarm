import sys
p = "/root/swarm_dev/v136/drone_agent.py"
s = open(p).read()
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)

# ---- constants
rep('''NIGHT_ALT_FEED = _flag("SP_NALT", "1")    # ... one frame thermal, the next colour, flipped as each frame arrives
''', '''NIGHT_ALT_FEED = _flag("SP_NALT", "1")    # ... one frame thermal, the next colour, flipped as each frame arrives
DARK_RUN = int(os.environ.get("SP_DARK_RUN", 3))            # on a dark night (colour frames show only grain): thermal frames per colour frame
DARK_LEVEL = float(os.environ.get("SP_DARK_LEVEL", 0.0))    # ... a night is dark when its colour frames' structure measure is under this
DARK_FRAMES = 6                                             # ... judged on this many colour frames taken at patrol height
LOOK_AHEAD_M = float(os.environ.get("SP_LOOK_AHEAD", 28.0))  # at night the drone faces the point this far along its route, not the
                                                             # way it flies: the thermal camera then sees into the next leg before the turn
TREP_NOW = _flag("SP_TREP_NOW", "1")      # a plain thermal man whose close-up failed once is reported though another close-up is on its way
''')

# ---- state
rep('''        self.prev_heading = None
        self.yaw_rate = 0.0
        self.last_dep = None
''', '''        self.prev_heading = None
        self.yaw_rate = 0.0
        self.feed_age = None
        self.th_run = 0
        self.dark = False
        self.dark_stats = []
        self.last_dep = None
''')

# ---- feed pattern
rep('''            next_thermal = int(round(state[FEED])) == 0
            action[THERMAL] = 1.0 if next_thermal else 0.0
''', '''            now_thermal = int(round(state[FEED])) == 1
            age = float(state[FRAME_AGE])
            if self.feed_age is None or age < self.feed_age - 1e-6:        # a new frame is on screen
                self.th_run = self.th_run + 1 if now_thermal else 0
            self.feed_age = age
            # on a dark night the colour frames show nothing: several thermal frames to each colour one (kept for the search record)
            next_thermal = (not now_thermal) or self.th_run < (DARK_RUN if self.dark else 1)
            action[THERMAL] = 1.0 if next_thermal else 0.0
''')

# ---- dark-night measure on night colour frames
rep('''            image, vfov, net, cand = observation["rgb"], COLOUR_VFOV_DEG, self.night_colour, NCOL_CAND
        else:
            return
''', '''            image, vfov, net, cand = observation["rgb"], COLOUR_VFOV_DEG, self.night_colour, NCOL_CAND
            if DARK_LEVEL > 0.0 and len(self.dark_stats) < DARK_FRAMES and phase >= FLYING and self._hag(state) >= 10.0:
                self.dark_stats.append(_structure(image))
                if len(self.dark_stats) >= DARK_FRAMES:
                    self.dark = float(np.median(self.dark_stats)) < DARK_LEVEL
        else:
            return
''')

# ---- helper: structure measure of a frame
rep('''def _box_gap(''', '''def _structure(image):
    """How much picture a colour frame holds beyond sensor grain: the spread of its 16-pixel block means over the
    spread of its pixels (grain alone averages out in a block; a lit scene does not)."""
    g = np.asarray(image, dtype=np.float32)
    if g.ndim == 3:
        g = g.mean(axis=2)
    h, w = (g.shape[0] // 16) * 16, (g.shape[1] // 16) * 16
    g = g[:h, :w]
    blocks = g.reshape(h // 16, 16, w // 16, 16).mean(axis=(1, 3))
    return float(blocks.std() / max(float(g.std()), 1e-6))


def _box_gap(''')

# ---- thermal report though a second close-up is on its way
rep('''            if self.zoom_wait is not None and self.zoom_wait[0] == i:
                continue                              # his close-up is on its way: it settles him with a look to know him by
''', '''            if self.zoom_wait is not None and self.zoom_wait[0] == i and not (TREP_NOW and tr.get("zoom_back")):
                continue                              # his close-up is on its way: it settles him with a look to know him by
''')
rep('''        k = len(self.men) - 1
        tr["man"] = k
        tr["reporter"] = True
        info = dict(day=False, wide=round(q["score"], 3), zoom=0.0, p=round(q["score"], 3), cls=0, dog=0.0, track=q["track"],
''', '''        k = len(self.men) - 1
        tr["man"] = k
        tr["reporter"] = True
        if self.zoom_wait is not None and self.zoom_wait[0] == q["track"]:
            tr["gather_wait"] = True                  # the close-up on its way is now his first look
        info = dict(day=False, wide=round(q["score"], 3), zoom=0.0, p=round(q["score"], 3), cls=0, dog=0.0, track=q["track"],
''')

# ---- look along the route
rep('''        to_go = self.route[self.waypoint] - xy
        distance = float(np.hypot(*to_go))
        h = math.radians(state[HEADING])
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
''', '''        to_go = self.route[self.waypoint] - xy
        distance = float(np.hypot(*to_go))
        h = math.radians(state[HEADING])
        want = math.atan2(to_go[0], to_go[1])
        if LOOK_AHEAD_M > 0.0 and self.day is False and not self.homing:
            look = self._look_point(np.asarray(xy, dtype=np.float64), distance)
            if look is not None:
                want = math.atan2(look[0], look[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
''')
rep('''    def _fly(self, state, action):
''', '''    def _look_point(self, xy, distance):
        """Where to face at night: the vector to the point LOOK_AHEAD_M further along the route. Near a turn that
        point is round the corner, so the thermal camera (a narrow cone 16-48 m ahead) sweeps the start of the next
        leg, which it never sees once the drone has turned onto it. None: face the way the drone flies."""
        if distance >= LOOK_AHEAD_M:
            return None
        left = LOOK_AHEAD_M - distance
        at = np.asarray(self.route[self.waypoint], dtype=np.float64)
        for j in range(self.waypoint + 1, len(self.route)):
            leg = np.asarray(self.route[j], dtype=np.float64) - at
            length = float(np.hypot(*leg))
            if length >= left:
                at = at + leg * (left / max(length, 1e-6))
                left = 0.0
                break
            at, left = at + leg, left - length
        vec = at - xy
        if float(np.hypot(*vec)) < 6.0:
            return None
        return vec

    def _fly(self, state, action):
''')
open(p, "w").write(s)
print("patched")
