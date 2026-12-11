

# ================================================================================================ v208: the night patrol
# At night the old patrol flew over the men: they heard the drone, hid or ran, and were then hard to find, to tell
# apart and to report once. This patrol never needs a close-up. The thermal camera shows a man at work from 100 m,
# far further than he hears the drone (60 m at most), so every man is reported on the thermal frame itself before the
# drone comes near him:
#   1. take off at once, while nobody is inside yet, and stay over the dock, turning: a lighthouse that reports every
#      man who comes within sight, long before he is near enough to hear it;
#   2. once every crew is inside (all are by 236 s), fly one loop round the park, nose swinging, looking far ahead;
#   3. land.
# Men are kept as tracks on the surveyed ground, so each is reported once.
N200 = _flag("SP_N200", "1")
N_HEIGHT_M = float(os.environ.get("SP_N_HEIGHT", 18.0))        # over the ground under the drone
N_LOOP_T = float(os.environ.get("SP_N_LOOP_T", 228.0))         # the loop starts at this patrol second
N_SPEED = float(os.environ.get("SP_N_SPEED", 5.0))
N_TILT = float(os.environ.get("SP_N_TILT", -25.0))             # looking ahead on the loop
N_WEAVE = float(os.environ.get("SP_N_WEAVE", 30.0))            # the nose swings this far either side of the track ...
N_WEAVE_S = float(os.environ.get("SP_N_WEAVE_S", 4.0))         # ... once in this many seconds
N_LH_RATE = float(os.environ.get("SP_N_LH_RATE", 45.0))        # lighthouse: degrees a second
N_LH_TILTS = tuple(float(v) for v in os.environ.get("SP_N_LH_TILTS", "-20,-20,-48").split(","))   # one per turn
N_OVERLAP_M = float(os.environ.get("SP_N_OVERLAP", 12.0))      # the loop goes on this far past its start
N_DIR = int(os.environ.get("SP_N_DIR", 1))
N_CAND = float(os.environ.get("SP_N_CAND", 0.3))               # a detection this sure is tracked
N_REP = float(os.environ.get("SP_N_REP", 0.8))                 # ... and this sure, on the frame itself, is reported
N_REP_LO = float(os.environ.get("SP_N_REP_LO", 0.75))          # ... or this sure, once N_REP_LO_HITS earlier frames found him nearly as sure
N_REP_LO_HITS = int(os.environ.get("SP_N_REP_LO_HITS", 3))
N_HITS = int(os.environ.get("SP_N_HITS", 2))                   # after this many frames found him a person
N_MIN_PX = float(os.environ.get("SP_N_MIN_PX", 20.0))          # box height on the reported frame
N_MIN_MAN_M = float(os.environ.get("SP_N_MIN_MAN", 0.9))       # ... and his height there in metres (a dog is 0.6)
N_INSIDE_M = float(os.environ.get("SP_N_INSIDE", 0.5))         # inside the fence by this much, wherever along the sight line he stands
# v208: a figure's place is sure to 0.2 m across the line of sight and only to a few metres along it (measured: p90
# 1.4 m, p99 5 m at any range). So inside and outside are judged on the whole stretch of the sight line he can stand
# on, and the way in is watched from the side, along the fence, where that stretch runs beside the fence, not over it.
N_ALONG_M = float(os.environ.get("SP_N_ALONG", 1.5))
N_ALONG_R = float(os.environ.get("SP_N_ALONG_R", 0.02))
N_SIDE_DEG = float(os.environ.get("SP_N_SIDE_DEG", 70.0))       # a view this far off the way in is as good as any
N_SIDE_COST = float(os.environ.get("SP_N_SIDE_COST", 0.3))      # degrees of view a metre of flying is worth
N_EAR_COST = float(os.environ.get("SP_N_EAR_COST", 40.0))       # passing within earshot once a man may be inside
N_SIDE_GATE_M, N_SIDE_GATE_R = 0.8, 0.006                       # a figure is followed this near across the sight line
N_REPORT_AGE = 0.33                                            # a report is pressed only while its frame is this fresh
N_SYNC = _flag("SP_N_SYNC", "1")                               # v209: men standing together are reported on one frame
N_GROUP_M = float(os.environ.get("SP_N_GROUP", 7.0))           # ... figures this near each other (in a chain) are together
N_SYNC_WAIT_S = float(os.environ.get("SP_N_SYNC_WAIT", 14.0))  # ... and one of them waits this long for such a frame
N_SYNC_GAP_S = 1.6                                             # a figure of the group not in this frame, seen this lately, is still there
N_GATE_M, N_GATE_R, N_GATE_V, N_GATE_MAX = 2.0, 0.03, 2.5, float(os.environ.get("SP_N_GATE_MAX", 18.0))
N_WALK_MPS, N_REACH_M, N_REACH_MAX = 1.2, 3.0, float(os.environ.get("SP_N_REACH_MAX", 45.0))
N_RUN_MPS, N_RUN_S = 5.5, 15.0
N_GONE_FRAMES = int(os.environ.get("SP_N_GONE", 4))            # a reported man not found where he was in this many frames has moved
N_HOME_MARGIN_S = float(os.environ.get("SP_N_HOME_S", 8.0))       # spare seconds over the time home
N_SAFE_M = float(os.environ.get("SP_N_SAFE", 63.0))             # nobody hears the drone from further than 60 m
N_RETREAT = _flag("SP_N_RETREAT", "1")                         # lighthouse: keep this far from men at the fence, so they step in unalarmed
N_HOLD = _flag("SP_N_HOLD", "1")                               # loop: stop short of a man not yet reported, while the time lasts
N_HOLD_S = float(os.environ.get("SP_N_HOLD_S", 30.0))
N_GATE = float(os.environ.get("SP_N_GATE", 0.0))                # fly this patrol only on nights darker than this (0: every night)
N_GATE_FRAMES = 6
N_WATCH_M = float(os.environ.get("SP_N_WATCH_M", 18.0))         # over the ground while standing off (dock turn, watching point)
N_DEP_GAIN = float(os.environ.get("SP_N_DEP_GAIN", 0.0))        # a watching point's worth per degree it looks down on the way in
N_DEP_CAP = 24.0
N_COVIS = int(os.environ.get("SP_N_COVIS", 0))                  # 1: a figure seen beside a reported man is not him, while followed; 2: also beside one taken up again
N_COVIS_GAP_PX = float(os.environ.get("SP_N_COVIS_PX", 6.0))    # ... their boxes this far apart in the picture
N_REARM = _flag("SP_N_REARM", "0")                             # "followed in from outside" starts again at any frame surely outside
N_TRK = int(os.environ.get("SP_N_TRK", 0))                      # 1: the joint, speed-aware tracker
N_COAST_S = float(os.environ.get("SP_N_COAST_S", 2.5))          # a track goes on at its own speed this long unseen
N_VEL_S = float(os.environ.get("SP_N_VEL_S", 2.5))              # its speed is taken over this much of its trail
N_VEL_MAX = float(os.environ.get("SP_N_VEL_MAX", 2.2))          # a walking man; a faster figure is followed without a forecast
N_JOIN_B = float(os.environ.get("SP_N_JOINB", 0.0))             # > 0: join a figure to a track only when bonus - cost pays (0: most joined first)
N_JOIN_B_REP = float(os.environ.get("SP_N_JOINB_REP", -1.0))     # ... the bonus for a reported man's track (< 0: the same)
N_MIX_MARGIN = float(os.environ.get("SP_N_MIX_MARGIN", 1.0))    # two tracks out of one detection: this much between the two ways of joining them
N_MIX_KEEP_S = float(os.environ.get("SP_N_MIX_KEEP", 4.0))      # a track hidden behind another man lives this long
N_MIXED_HOLD = _flag("SP_N_MIXED_HOLD", "1")                   # a box two tracks fall into is not reported
N_MIXED_HITS = int(os.environ.get("SP_N_MIXED_HITS", 2))        # ... the other track having been found a person this often
N_MIXED_S = float(os.environ.get("SP_N_MIXED_S", 2.0))          # ... and seen this lately
N_AGREF = int(os.environ.get("SP_N_AGREF", 0))                  # 1: a man taken up again is followed in the ledger from there
N_AGREF_M = float(os.environ.get("SP_N_AGREF_M", 99.0))         # ... if he stands within this of where the ledger had him
N_ONEM = int(os.environ.get("SP_N_ONEM", 0))                    # 1: a reported man's figure counts as a figure whatever its height
N_OUT_MID = float(os.environ.get("SP_N_OUT_MID", 0.0))          # > 0: outside the fence = the middle estimate this far outside
N_IN_MID = float(os.environ.get("SP_N_IN_MID", 0.0))            # > 0: inside = the middle estimate this far inside (and the frame before, half of it)
N_COUNT = int(os.environ.get("SP_N_COUNT", 0))                  # 1: more figures in one frame than reported men who can be among them: the furthest from those men are new
N_COUNT_M = float(os.environ.get("SP_N_COUNT_M", 4.0))          # ... further by this much than the first figure left to them
N_NOWAIT = int(os.environ.get("SP_N_NOWAIT", 0))                # 1: a man followed in, beside the reported men of his group, does not wait; 2: any free man
N_MOP = _flag("SP_N_MOP", "0")                                # after the loop: search the cells no frame has held closely
N_MOP_VIEW_M = float(os.environ.get("SP_N_MOP_VIEW", 22.0))     # look at a patch from this far over the ground
N_MOP_MIN = int(os.environ.get("SP_N_MOP_MIN", 4))              # a patch worth a visit has at least this many cells
N_MOP_PATCH_M = float(os.environ.get("SP_N_MOP_PATCH", 9.0))    # cells this near each other make one patch
N_MOP_SPARE_S = float(os.environ.get("SP_N_MOP_SPARE", 6.0))    # seconds kept in hand over the time home
N_MOP_LOOK_S = float(os.environ.get("SP_N_MOP_LOOK", 7.0))      # at most this long on one patch once there
N_MOP_PIXEL_M = float(os.environ.get("SP_N_MOP_PIXEL", 0.079))  # the rule says 0.0833 m of ground per pixel
N_MOP_HOME0 = float(os.environ.get("SP_N_MOP_HOME0", 25.0))     # time home from a place with a clear line to the dock: this ...
N_MOP_HOME1 = float(os.environ.get("SP_N_MOP_HOME1", 0.34))     # ... plus this per metre (logged: 11 + 0.32 d, at most 7 s more)
N_MOP_REACH_M = float(os.environ.get("SP_N_MOP_REACH", 48.0))   # look from no further from the dock than this
N_CREW = int(os.environ.get("SP_N_CREW", 0))                   # 1: keep the crew in the picture; 2: and hold the loop for it
N_CREW_FOV = float(os.environ.get("SP_N_CREW_FOV", 38.0))       # degrees of the picture's width used for the crew
N_CREW_R_M = float(os.environ.get("SP_N_CREW_R", 45.0))         # a figure this near the way in or a reported man is the crew's
N_CREW_MEM_S = float(os.environ.get("SP_N_CREW_MEM", 60.0))     # a reported man's last place is kept in the picture this long
N_CREW_OPEN_S = float(os.environ.get("SP_N_CREW_OPEN", 20.0))   # an unreported figure seen this recently keeps the crew open
N_CREW_SPARE_S = float(os.environ.get("SP_N_CREW_SPARE", 12.0)) # the hold ends this many seconds before the time home
N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR", 0.0))    # stand this near the crew's middle (0 = keep the station)
N_CREW_NEAR_EAR = _flag("SP_N_CREW_NEAR_EAR", "1")              # ... but not within the hearing distance
N_CREW_SIDE = _flag("SP_N_CREW_SIDE", "0")                      # circle round a crew whose men stay merged or held
N_CS_WAIT_S = float(os.environ.get("SP_N_CS_WAIT", 8.0))
N_CS_DEG = float(os.environ.get("SP_N_CS_DEG", 35.0))
N_CS_MAX = int(os.environ.get("SP_N_CS_MAX", 2))
N_CS_GAP_S = float(os.environ.get("SP_N_CS_GAP", 25.0))
N_CREW_FIT = _flag("SP_N_CREW_FIT", "0")                        # back off until the crew fits in the picture
N_FIT_MAX_M = float(os.environ.get("SP_N_FIT_MAX", 75.0))
N_FIT_GAP_S = float(os.environ.get("SP_N_FIT_GAP", 8.0))
N_CREW_HOLE = _flag("SP_N_CREW_HOLE", "0")                      # a quiet way in ranks after the reported men
N_CREW_HOLE_S = float(os.environ.get("SP_N_CREW_HOLE_S", 6.0))
N_HEAD = int(os.environ.get("SP_N_HEAD", 0))                   # 1: no report once the reported men fill the head count
N_HEAD_S = float(os.environ.get("SP_N_HEAD_S", 0.8))
N_DEBUG = _flag("SP_N_DEBUG", "0")
N_ALWAYS = _flag("SP_N_ALWAYS", "0")                           # test: fly this patrol by day too
# v202: who is who. A track is only a few seconds of one figure followed frame to frame. The men already reported are
# kept in a ledger: where each was last surely seen, and when. A figure is a new man only if no reported man can have
# walked to where it stands, or if it was followed in from outside the fence.
N_EAR_M = 1.6
N_REACH_R = 0.03                                               # a far figure's place is this much less sure, per metre
N_V_WALK = float(os.environ.get("SP_N_V_WALK", 1.9))           # no thief walks faster (1.8 m/s)
N_V_RUN = float(os.environ.get("SP_N_V_RUN", 6.5))
N_SLOW_S = 2.0                                                 # a figure followed this long, no faster than ...
N_SLOW_MPS = 2.4                                               # ... this, is walking
N_CHAIN_S = float(os.environ.get("SP_N_CHAIN_S", 1.2))         # a reported man is followed only frame to frame
N_TRACK_GAP_S = float(os.environ.get("SP_N_TRACK_GAP", 3.0))   # a track not found again in this long is over
N_SURE_P = 0.6
N_TALL_M = float(os.environ.get("SP_N_TALL", 1.3))             # a standing figure (a dog is under 1 m from afar)
N_TALL_HITS = int(os.environ.get("SP_N_TALL_HITS", 2))
N_MAX_MAN_M = float(os.environ.get("SP_N_MAX_MAN", 2.15))       # a taller or wider box holds more than one man
N_MAX_WIDE_M = float(os.environ.get("SP_N_MAX_WIDE", 1.1))
N_DOG_SHARE = 0.15
N_OUT_M = float(os.environ.get("SP_N_OUT", 0.5))                # clearly outside the fence, wherever along the sight line
N_ENTRY_GAP_S = 1.6
N_FIX = _flag("SP_N_FIX", "1")                                 # stop turning to look at a figure
N_FIX_S = float(os.environ.get("SP_N_FIX_S", 6.0))
N_FIX_COOL_S = 30.0
N_FIX_COOL_M = 8.0
N_FENCE_LO, N_FENCE_HI = -30.0, 4.0                            # a figure this near the fence line is on its way in
N_STARE_S = float(os.environ.get("SP_N_STARE_S", 160.0))       # a split crew's second group comes within 156 s
N_LOOP_LATEST = float(os.environ.get("SP_N_LOOP_LATEST", 236.0))
N_STATION_MAX_M = float(os.environ.get("SP_N_STATION_MAX", 71.5))  # watch a way in from no further than this: a short man is 20 px
N_STATION_GO_M = float(os.environ.get("SP_N_STATION_GO", 130.0))    # ... and go no further than this along the loop for it
N_W, N_H = 640, 512
N_PIX = 2.0 * math.tan(math.radians(THERMAL_VFOV_DEG) / 2.0) / N_H


def _n_speeds(path, cruise):
    """The fastest each point of a path is passed so the sharp turns ahead are still made."""
    n = len(path)
    speeds = np.full(n, cruise)
    for i in range(2, n - 2):
        a, b = path[i] - path[i - 2], path[i + 2] - path[i]
        na, nb = float(np.hypot(*a)), float(np.hypot(*b))
        if na > 0 and nb > 0 and float(a @ b) < na * nb * math.cos(math.radians(35.0)):
            speeds[i] = min(speeds[i], 2.0)
    for i in range(n - 2, -1, -1):
        speeds[i] = min(speeds[i], math.sqrt(speeds[i + 1] ** 2 + 2.0 * 1.2 * 2.0))
    return speeds


class NightPatrol:
    def __init__(self, legacy):
        self.L = legacy
        self.net = Detector("model_night200.onnx")
        try:
            self.net(np.zeros((N_H, N_W, 1), dtype=np.float32))
        except Exception:  # noqa: BLE001
            pass
        try:
            self.ring_world = np.asarray(np.load(os.path.join(HERE, "loop200.npy")), dtype=np.float64)
        except Exception:  # noqa: BLE001
            self.ring_world = None
        self.reset()

    def reset(self):
        self.on = False
        self.n = 0
        self.hist = []
        self.tracks = []
        self.next_id = 0
        self.men = []                 # the ledger: one entry per man reported
        self.crew_held = False        # the loop was held for the crew
        self.n_head = 0               # the most sure separate man figures seen in one frame
        self.side_req = None          # since when a crew's figure is stuck (merged, crowded, held, waiting)
        self.side_n = 0
        self.side_t = -1e9
        self.fit_t = -1e9
        self.xy_now = None
        self.reports = 0
        self.held = np.zeros(ACTION_DIM, dtype=np.float32)
        self.last_age = None
        self.frame_id = 0
        self.queue = []
        self.stage = "lighthouse"
        self.path = None
        self.speeds = None
        self.idx = 0
        self.home_dir = -1
        self.tilt_cmd = N_LH_TILTS[0]
        self.turned = 0.0
        self.prev_heading = None
        self.fence = None
        self.ring = None
        self.log = []
        self.frame_log = []
        self.anchor = None
        self.anchor_idx = None
        self.anchor_dir = 0
        self.rest = None              # a group half reported: (frame id, how many done, how many figures, where)
        self.hold_used = 0.0
        self.tf = 0.0
        self.gate = None if N_GATE > 0.0 else True     # None: the night's darkness is still being measured
        self.gate_stats = []
        self.handback = False
        self.focus = None             # the figure the camera is held on
        self.hole = None              # the way in the crew uses, once men were seen at the fence
        self.cool = []                # places looked at and found nothing: (xy, until)
        self.eye = np.zeros(3)
        self.cells = None             # the park's cells, east, north, height over the dock ...
        self.cell_up = None           # ... the ground's upward normal at each ...
        self.cov = None               # ... and whether a frame has held it closely
        self.mop = None               # the patch being looked at after the loop

    def start(self):
        L = self.L
        if self.net.session is None or self.ring_world is None or L.fence is None or not L.park.ok:
            return False
        self.fence = np.asarray(L.fence, dtype=np.float64)
        self.ring = self.ring_world - np.asarray(L.park.off, dtype=np.float64)[None, :]
        if not bool(np.all(_clear(self.fence, self.ring, 8.0))):
            return False
        self.k_dock = int(np.argmin(np.hypot(*self.ring.T)))
        self.on = True
        return True

    # -------------------------------------------------------------- main loop

    def act(self, observation):
        L = self.L
        state = np.asarray(observation["state"], dtype=np.float64)
        self.n += 1
        heading = float(state[HEADING])
        if self.prev_heading is not None:
            self.turned += (heading - self.prev_heading + 180.0) % 360.0 - 180.0
        self.prev_heading = heading
        self.hist.append((self.n, heading, float(state[TILT])))
        del self.hist[:-25]
        phase = int(round(state[PHASE]))
        t = 390.0 - float(state[TIME_LEFT])
        action = np.zeros(ACTION_DIM, dtype=np.float32)
        action[THERMAL] = 1.0
        action[NIGHT_MODE] = 1.0
        if int(round(state[LASER_STATUS])) == LASER_NORMAL:
            p = np.asarray(state[LASER_PT], dtype=np.float64)
            L.park.calibrate(p, L._on_object(p[0], p[1]))
        try:
            self._see(observation, state, t)
        except Exception:  # noqa: BLE001 - a frame that cannot be read reports nothing
            self.queue = []
            if N_DEBUG:
                raise
        if phase == DOCKED:
            action[TAKE_OFF] = 0.0 if self.held[TAKE_OFF] > 0.5 else 1.0
        elif phase == FLYING:
            try:
                self._fly(state, action, t)
            except Exception:  # noqa: BLE001 - hover, and come home in time
                if N_DEBUG:
                    raise
                action[0:4] = 0.0
                if float(state[TIME_LEFT]) < 70.0:
                    action[RETURN_HOME] = 0.0 if self.held[RETURN_HOME] > 0.5 else 1.0
        if self.gate is None:
            action[THERMAL] = 0.0
            action[3] = 0.0
            self.tilt_cmd = -45.0
        action[GIMBAL] = float(np.clip(self.tilt_cmd / 90.0, -1.0, 1.0))
        self._report(action, state, t)
        self.held = action
        return action

    # -------------------------------------------------------------- flight

    def _move(self, action, h, to_go, speed):
        distance = float(np.hypot(*to_go))
        if distance < 1e-6:
            return
        east, north = to_go / distance * min(speed, distance)
        action[0] = np.clip((east * math.sin(h) + north * math.cos(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)
        action[1] = np.clip((east * math.cos(h) - north * math.sin(h)) / MAX_HORIZONTAL_MPS, -1.0, 1.0)

    def _height(self, state, action, xy):
        vel = np.asarray(state[VELOCITY], dtype=np.float64)[:2]
        below = 0.5 * (float(self.L._ground(xy)[0]) + float(self.L._ground(xy + vel * 1.0)[0]))
        want = N_WATCH_M if (self.stage == "lighthouse" and self.gate is not None) else N_HEIGHT_M
        rise = below + want - float(state[HEIGHT])
        action[2] = np.clip(rise / (3.0 if rise >= 0.0 else 2.0), -1.0, 1.0)

    def _enter_loop(self, xy):
        ring = self.ring
        n = len(ring)
        k0 = int(np.argmin(np.hypot(*(ring - xy).T)))
        step = 1 if N_DIR >= 0 else -1
        order = [(k0 + step * i) % n for i in range(n + int(N_OVERLAP_M // 2.0) + 1)]
        self.path = ring[order]
        self.speeds = _n_speeds(self.path, N_SPEED)
        self.idx = 0
        self.stage = "loop"
        self.focus = None
        self.hole = None

    def _aim(self, state, action, h, target):
        """Turn the nose and the camera onto a point on the ground."""
        xy = np.asarray(state[POSITION], dtype=np.float64)
        d = np.asarray(target, dtype=np.float64)[:2] - xy
        want = math.atan2(d[0], d[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = float(np.clip(2.5 * math.degrees(err) / 90.0, -1.0, 1.0))
        z = float(self.L._ground(np.asarray(target, dtype=np.float64)[:2])[0]) + 0.9
        dep = math.degrees(math.atan2(float(state[HEIGHT]) - z, max(1.0, float(np.hypot(*d)))))
        self.tilt_cmd = float(np.clip(-dep, -60.0, -8.0))

    def _aim_point(self):
        """Where the camera is held: on the way in while it is watched, else on the figure looked at."""
        if N_CREW and self.men and self.stage == "lighthouse" and getattr(self, "xy_now", None) is not None:
            pts = self._crew_points()
            if pts:
                return self._crew_aim(self.xy_now, pts)
        if self.hole is not None:
            near = [tr["xy"] for tr in self.tracks if not tr["dead"] and self.tf - tr["t"] <= 1.5 and tr["sum_p"] > tr["sum_d"]
                    and float(np.hypot(*(tr["xy"] - self.hole["xy"]))) <= 22.0 and not tr["reported"]]
            if near:
                return 0.5 * (np.mean(np.asarray(near), axis=0) + self.hole["in"])
            return self.hole["in"]
        if self.focus is not None:
            tr = self._track(self.focus["tid"])
            if tr is not None:
                return tr["xy"]
        return None

    def _crew_base(self):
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
                             span=round(s_now), now=round(best[2])))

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

    def _crew_side(self, xy):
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
        for frac in (1.0, 0.6):
            for sgn in (1.0, -1.0):
                a = math.radians(N_CS_DEG * frac) * sgn
                ca, sa = math.cos(a), math.sin(a)
                to = mid + np.array([ca * off[0] - sa * off[1], sa * off[0] + ca * off[1]])
                if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                    continue
                if N_CREW_NEAR_EAR:
                    seg = to - xy
                    L2 = max(1e-9, float(seg @ seg))
                    u = np.clip(((P - xy) @ seg) / L2, 0.0, 1.0)
                    near = float(np.min(np.hypot(*(P - (xy + u[:, None] * seg)).T)))
                    now = float(np.min(np.hypot(*(P - xy).T)))
                    sag = r * (1.0 - math.cos(0.5 * abs(a)))
                    if near < min(self._safe_ground_m() + 1.0, now - 1.0 - sag):
                        continue
                los = (mid - to) / max(1e-6, float(np.hypot(*(mid - to))))
                across = 1.0 - abs(float(los @ axis)) if axis is not None else 0.5
                if best is None or across > best[0]:
                    best = (across, to)
            if best is not None:
                break
        if best is None:
            return
        self.anchor = best[1]
        self.anchor_idx = None
        self.anchor_dir = 0
        self.side_n += 1
        self.side_t = tf
        self.log.append(dict(t=round(tf, 1), what="crew side", to=[round(float(v), 1) for v in best[1]], r=round(r, 1), n=self.side_n))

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

    def _track(self, tid):
        for tr in reversed(self.tracks):
            if tr["id"] == tid:
                return None if tr["dead"] else tr
        return None

    def _fly(self, state, action, t):
        xy = np.asarray(state[POSITION], dtype=np.float64)
        h = math.radians(float(state[HEADING]))
        left = float(state[TIME_LEFT])
        self.xy_now = xy
        if self.stage == "lighthouse" and N_CREW and self.men:
            self._crew_station(xy)
            if N_CREW_SIDE:
                self._crew_side(xy)
            if N_CREW_FIT:
                self._crew_fit(xy)
        if self.stage == "lighthouse":
            busy = self.hole is not None and self.tf - self.hole["fresh"] <= 3.0
            hold = N_CREW >= 2 and t >= N_LOOP_T and self._crew_open(xy, left)
            if hold and not self.crew_held:
                self.crew_held = True
                self.log.append(dict(t=round(self.tf, 1), what="crew hold", men=len(self.men)))
            if t >= N_LOOP_T and not (busy and t < N_LOOP_LATEST) and not hold:
                if self.crew_held:
                    self.log.append(dict(t=round(self.tf, 1), what="crew hold end", men=len(self.men), left=round(left, 1)))
                self._enter_loop(xy)
            else:
                # over the dock, turning; the camera looks far on most turns and near on the others. A figure found
                # is looked at until it is settled. A crew at the fence within earshot is given room: the lighthouse
                # moves along the loop until it is out of it, the camera still on them.
                if self.anchor is None:
                    self.anchor = np.zeros(2)
                aim = self._aim_point() if N_FIX else None
                if N_RETREAT:
                    pts = []
                    if self.hole is not None and not self.hole.get("stationed"):
                        pts.append(self.hole["xy"])
                        self.hole["stationed"] = True
                    if pts:
                        self._retreat(xy, np.asarray(pts, dtype=np.float64))
                to_go = self.anchor - xy
                dist = float(np.hypot(*to_go))
                if self.anchor_idx is not None and dist > 4.0:
                    # along the loop towards the new place
                    k = int(np.argmin(np.hypot(*(self.ring - xy).T)))
                    n = len(self.ring)
                    fwd = (self.anchor_idx - k) % n
                    step = self.anchor_dir if self.anchor_dir else (1 if fwd <= n - fwd else -1)
                    if 2 < (fwd if step > 0 else n - fwd) < n - 4:
                        to_go = self.ring[(k + 3 * step) % n] - xy
                        dist = max(dist, 6.0)
                self._move(action, h, to_go, min(MAX_HORIZONTAL_MPS, 0.8 * dist))
                self._height(state, action, xy)
                if aim is not None:
                    self._aim(state, action, h, aim)
                else:
                    action[3] = float(np.clip(N_LH_RATE / 90.0, -1.0, 1.0))
                    self.tilt_cmd = N_LH_TILTS[int(abs(self.turned) // 360.0) % len(N_LH_TILTS)]
                return
        last = len(self.path) - 1
        if self.stage == "loop":
            window = self.path[self.idx:self.idx + 12]
            self.idx += int(np.argmin(np.hypot(*(window - xy).T)))
            if self.idx >= last - 1 or left < self._home_s(xy):
                self.stage = "mop" if (N_MOP and self.idx >= last - 1 and self.cov is not None) else "home"
                if self.stage == "mop":
                    self.log.append(dict(t=round(self.tf, 1), what="mop start", left=int((~self.cov).sum()), cells=int(len(self.cov))))
            else:
                carrot = self.path[min(last, self.idx + 3)]
                d = self.path[min(last, self.idx + 4)] - self.path[max(0, self.idx - 1)]
                track = math.atan2(d[0], d[1])
                ph = (t / N_WEAVE_S) % 1.0
                tri = 4.0 * ph - 1.0 if ph < 0.5 else 3.0 - 4.0 * ph
                rate = (4.0 * N_WEAVE / N_WEAVE_S) * (1.0 if ph < 0.5 else -1.0)
                terr = (track + math.radians(N_WEAVE * tri) - h + math.pi) % (2 * math.pi) - math.pi
                action[3] = float(np.clip((rate + math.degrees(terr)) / 90.0, -1.0, 1.0))
                self.tilt_cmd = N_TILT
                aim = self._aim_point() if N_FIX else None
                if aim is not None:
                    self._aim(state, action, h, aim)
                speed = float(self.speeds[self.idx])
                if N_HOLD and self.hold_used < N_HOLD_S and self._slack_s(xy, left) > 15.0 and self._unsettled_ahead(xy):
                    speed = 0.0
                    self.hold_used += 0.1
                self._move(action, h, carrot - xy, speed)
                self._height(state, action, xy)
                return
        if self.stage == "mop":
            if self._mop(state, action, xy, h, left):
                return
            self.stage = "home"
            self.log.append(dict(t=round(self.tf, 1), what="mop end", left=int((~self.cov).sum())))
        # home: press return once the straight line to the dock stays inside the fence, else follow the loop round the
        # shorter way to its point nearest the dock
        if _line_clear(self.fence, xy, (0.0, 0.0)):
            action[RETURN_HOME] = 0.0 if self.held[RETURN_HOME] > 0.5 else 1.0
            return
        ring = self.ring
        n = len(ring)
        k = int(np.argmin(np.hypot(*(ring - xy).T)))
        fwd = (self.k_dock - k) % n
        step = 1 if fwd <= n - fwd else -1
        to_go = ring[(k + 3 * step) % n] - xy
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = float(np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0))
        self._move(action, h, to_go, MAX_HORIZONTAL_MPS)
        self._height(state, action, xy)
        self.tilt_cmd = N_TILT

    def _lay_cells(self):
        """The park in 2 m cells inside the fence, each on the surveyed ground, with the ground's normal there."""
        f = self.fence
        gx = np.arange(float(f[:, 0].min()) + 1.0, float(f[:, 0].max()), 2.0)
        gy = np.arange(float(f[:, 1].min()) + 1.0, float(f[:, 1].max()), 2.0)
        u, v = np.meshgrid(gx, gy)
        pts = np.column_stack([u.ravel(), v.ravel()])
        pts = pts[np.asarray(_inside(f, pts), dtype=bool)]
        hgt = self.L.park.heights
        z = np.asarray(hgt(pts), dtype=np.float64)
        dx = (np.asarray(hgt(pts + [1.0, 0.0]), dtype=np.float64) - np.asarray(hgt(pts - [1.0, 0.0]), dtype=np.float64)) / 2.0
        dy = (np.asarray(hgt(pts + [0.0, 1.0]), dtype=np.float64) - np.asarray(hgt(pts - [0.0, 1.0]), dtype=np.float64)) / 2.0
        up = np.column_stack([-dx, -dy, np.ones(len(pts))])
        self.cells = np.column_stack([pts, z])
        self.cell_up = up / np.linalg.norm(up, axis=1)[:, None]
        self.cov = np.zeros(len(pts), dtype=bool)

    def _mark(self, pose, hag):
        """Keep the book of searched cells as the simulator does (coverage.py), a little stricter: the frame's edge
        strip does not count, nor a frame from above 19.8 m, and a pixel may span N_MOP_PIXEL_M of ground."""
        if self.cells is None:
            self._lay_cells()
        if not 2.0 < hag <= 19.8:
            return
        off = self.cells - pose.eye
        depth = off @ pose.fwd
        half_up = math.tan(math.radians(THERMAL_VFOV_DEG) / 2.0)
        half_across = half_up * N_W / N_H
        ahead = depth > 0.5
        safe = np.where(ahead, depth, 1.0)
        held = ahead & (np.abs(off @ pose.right) <= 0.94 * half_across * safe) & (np.abs(off @ pose.up) <= 0.94 * half_up * safe)
        dist = np.sqrt(np.einsum("ij,ij->i", off, off))
        facing = -np.einsum("ij,ij->i", off, self.cell_up) / np.maximum(dist, 1e-9)
        pitch = 2.0 * half_up / N_H
        area = (safe * pitch) ** 2 * (safe / np.maximum(dist, 1e-9)) / np.maximum(facing, 1e-9)
        self.cov |= held & (facing > 0.0) & (np.sqrt(area) <= N_MOP_PIXEL_M)

    def _mop_home_s(self, xy):
        """Seconds to keep for the way home from a place during the mop-up."""
        if float(np.hypot(*xy)) <= N_MOP_REACH_M + 6.0 and _line_clear(self.fence, xy, (0.0, 0.0)):
            return N_MOP_HOME0 + N_MOP_HOME1 * float(np.hypot(*xy))
        return self._home_s(xy) + N_MOP_SPARE_S

    def _mop_pick(self, xy, left):
        """The patch of unsearched cells worth the most for the time it takes, among those the time allows: its cells,
        where to look at it from, and until when."""
        todo = np.flatnonzero(~self.cov)
        if len(todo) < N_MOP_MIN:
            return None
        P = self.cells[todo, :2]
        best = None
        for i in range(0, len(todo), max(1, len(todo) // 60)):
            near = np.hypot(*(P - P[i]).T) <= N_MOP_PATCH_M
            n = int(near.sum())
            if n < N_MOP_MIN:
                continue
            c = P[near].mean(axis=0)
            gap = float(np.hypot(*(c - xy)))
            at = xy.copy() if gap <= N_MOP_VIEW_M + 3.0 else c + (xy - c) / gap * N_MOP_VIEW_M
            go = float(np.hypot(*(at - xy)))
            if go > 1.0 and not (_line_clear(self.fence, xy, at) and bool(_inside(self.fence, at[None])[0])):
                continue
            if float(np.hypot(*at)) > N_MOP_REACH_M:
                continue
            need = go / 4.2 + 4.0
            if left - need < self._mop_home_s(at):
                continue
            worth = n / (need + 3.0)
            if best is None or worth > best[0]:
                best = (worth, todo[near], at, need, n)
        if best is None:
            return None
        self.log.append(dict(t=round(self.tf, 1), what="mop", cells=best[4], at=[round(float(v), 1) for v in best[2]], need=round(best[3], 1)))
        return dict(idx=best[1], at=best[2], until=self.tf + best[3] + N_MOP_LOOK_S, n=best[4])

    def _mop(self, state, action, xy, h, left):
        """After the loop: fly to a patch of cells no frame has held closely and look at what is left of it; True while
        there is a patch and the time for it."""
        M = self.mop
        if M is not None:
            rest = M["idx"][~self.cov[M["idx"]]]
            if self.tf > M["until"] or len(rest) < max(1, N_MOP_MIN // 2):
                M = self.mop = None
        if left < self._mop_home_s(xy):
            self.mop = None
            return False
        if M is None:
            M = self.mop = self._mop_pick(xy, left)
            if M is None:
                return False
            rest = M["idx"]
        to_go = M["at"] - xy
        dist = float(np.hypot(*to_go))
        if dist > 1.0:
            self._move(action, h, to_go, min(MAX_HORIZONTAL_MPS, 0.8 * dist))
        self._height(state, action, xy)
        self._aim(state, action, h, self.cells[rest, :2].mean(axis=0))
        return True

    def _slack_s(self, xy, left):
        """Seconds to spare if the rest of the loop is flown at its usual pace and the drone then goes home."""
        last = len(self.path) - 1
        rest = 2.0 * max(0, last - self.idx)
        return left - rest / 3.8 - self._home_s(self.path[last])

    def _home_s(self, xy):
        """Seconds to be back in the dock from here: round the loop the shorter way to its point nearest the dock (the
        return is pressed sooner, wherever the straight line home is clear), then the dock's own return and landing,
        which takes 13 s and a third of a second per metre."""
        ring = self.ring
        n = len(ring)
        k = int(np.argmin(np.hypot(*(ring - xy).T)))
        fwd = (self.k_dock - k) % n
        along = 2.0 * min(fwd, n - fwd) + float(np.hypot(*(ring[k] - xy)))
        return along / 4.3 + 20.0 + 0.33 * float(np.hypot(*ring[self.k_dock])) + N_HOME_MARGIN_S

    def _safe_ground_m(self):
        """Ground distance beyond which no man hears the drone at its height."""
        return math.sqrt(max(1.0, N_SAFE_M ** 2 - (N_HEIGHT_M - N_EAR_M) ** 2))

    def _fence_dir(self, xy):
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
            if N_DEP_GAIN > 0.0:
                u += N_DEP_GAIN * min(N_DEP_CAP, self._look_down(p, H, g))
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
                self.log.append(dict(t=round(self.tf, 1), what="stay", gap=round(here, 1), angle=round(best[4]),
                                     down=round(self._look_down(xy, H, here), 1)))
            return
        self.anchor = ring[best[1]].copy()
        self.anchor_idx = best[2]
        self.anchor_dir = best[3]
        self.log.append(dict(t=round(self.tf, 1), what="retreat", to=[round(float(v), 1) for v in self.anchor], near=round(here, 1),
                             go=round(best[5], 1), straight=best[2] is None, gap=round(float(gap[best[1]]), 1),
                             angle=round(best[4]), way=best[3], down=round(self._look_down(self.anchor, H, float(gap[best[1]])), 1)))

    def _look_down(self, p, H, g):
        """Degrees a camera at the watching height over p looks down on a man standing at H, g metres away over the ground."""
        return math.degrees(math.atan2(float(self.L._ground(np.asarray(p, dtype=np.float64))[0]) + N_WATCH_M
                                       - float(self.L._ground(np.asarray(H, dtype=np.float64))[0]) - 0.9, max(1.0, g)))

    def _unsettled_ahead(self, xy):
        """A man not yet reported, inside (or about to be), near enough to hear the drone soon."""
        safe = self._safe_ground_m()
        for tr in self.tracks:
            if tr["dead"] or tr["reported"] or self.tf - tr["t"] > 4.0 or tr["hits"] < 1 or tr["sum_p"] <= 2.0 * tr["sum_d"]:
                continue
            d = float(np.hypot(*(tr["xy"] - xy)))
            if 12.0 < d < safe and tr["inb"] > -3.0 and ((tr["entry"] and tr["out_n"] >= 2) or not self._explained(tr, tr["xy"], d, self.tf)):
                return True
        return False

    # -------------------------------------------------------------- perception

    def _pose(self, state, age):
        age = max(0.0, min(0.6, age))
        vel = np.asarray(state[VELOCITY], dtype=np.float64)
        eye = np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64) - vel * age
        k = self.n - age * 10.0
        hist = self.hist
        heading, tilt = hist[-1][1], hist[-1][2]
        if k <= hist[0][0]:
            heading, tilt = hist[0][1], hist[0][2]
        else:
            for (n0, h0, t0), (n1, h1, t1) in zip(hist[:-1], hist[1:]):
                if n0 <= k <= n1:
                    f = (k - n0) / max(1e-6, n1 - n0)
                    heading = h0 + ((h1 - h0 + 180.0) % 360.0 - 180.0) * f
                    tilt = t0 + (t1 - t0) * f
                    break
        return Pose(eye, heading, tilt)

    def _see(self, observation, state, t):
        age = float(state[FRAME_AGE])
        new = self.last_age is None or age < self.last_age - 1e-6
        self.last_age = age
        if (new and self.gate is None and int(round(state[FEED])) == 0 and int(round(state[PHASE])) >= 1
                and float(state[HEIGHT]) - float(self.L._ground(np.asarray(state[POSITION], dtype=np.float64))[0]) >= 12.0):
            self.gate_stats.append(float(np.mean(np.asarray(observation["rgb"])[::4, ::4])))
            if len(self.gate_stats) >= N_GATE_FRAMES:
                self.gate = float(np.median(self.gate_stats)) < N_GATE
                self.handback = not self.gate
                self.log.append(dict(t=round(t, 1), what="gate", level=round(float(np.median(self.gate_stats)), 4), dark=bool(self.gate)))
        if not new or int(round(state[FEED])) != 1:
            return
        self.frame_id += 1
        self.queue = []
        L = self.L
        pose = self._pose(state, age)
        tf = t - age
        self.tf = tf
        self.eye = pose.eye
        hag = float(pose.eye[2]) - float(L._ground(pose.eye[:2])[0])
        if N_MOP:
            self._mark(pose, hag)
        seen = []
        for c, s, x0, y0, x1, y1 in self.net(observation["thermal"]):
            if c > 1 or s < N_CAND:
                continue
            lift = 0.9 if c == 0 else 0.3
            ray = pose.ray((x0 + x1) / 2.0, (y0 + y1) / 2.0, N_W, N_H, THERMAL_VFOV_DEG)
            xy = L._hit(pose.eye, ray, lift=lift, reach=180.0)
            if xy is None:
                continue
            xy = np.asarray(xy, dtype=np.float64)
            r = float(np.linalg.norm(np.array([xy[0], xy[1], float(L._ground(xy)[0]) + lift]) - pose.eye))
            dep = math.asin(min(1.0, max(0.0, -float(ray[2]))))
            hm = (float(y1) - float(y0)) * N_PIX * r / max(0.3, math.cos(dep))
            inb = float(L._inside_by(xy))
            g = xy - pose.eye[:2]
            rg = float(np.hypot(*g))
            g = g / max(1e-6, rg)
            dl = N_ALONG_M + N_ALONG_R * rg
            ends = (inb, float(L._inside_by(xy - g * dl)), float(L._inside_by(xy + g * dl)))
            lo, hi = min(ends), max(ends)
            if c == 0:
                # the same figure placed by its feet: right for a man crouching or stooping, whose middle is lower
                # than a standing man's, and too far for one whose legs are hidden. The two places bound where he is.
                foot = L._hit(pose.eye, pose.ray((x0 + x1) / 2.0, float(y1), N_W, N_H, THERMAL_VFOV_DEG), lift=0.05, reach=180.0)
                if foot is not None:
                    foot = np.asarray(foot, dtype=np.float64)
                    fin = float(L._inside_by(foot))
                    lo, hi = min(lo, fin), max(hi, fin)
                    if hm < N_TALL_M:
                        xy, inb = foot, fin
                        r = float(np.linalg.norm(np.array([xy[0], xy[1], float(L._ground(xy)[0]) + 0.5]) - pose.eye))
            seen.append(dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=r, dep=dep,
                             tr=None, other=0.0, hm=hm, inb=inb, in_lo=lo, in_hi=hi, why=None, g=g))
        # one object found as both a person and a dog: keep the surer, remember the other's score
        seen.sort(key=lambda o: -o["s"])
        kept = []
        for o in seen:
            twin = next((q for q in kept if _iou(q["box"], o["box"]) > 0.45), None)
            if twin is None:
                kept.append(o)
            elif twin["c"] != o["c"]:
                twin["other"] = max(twin["other"], o["s"])
        for o in kept:
            o["p"], o["d"] = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
        self._associate(kept, tf)
        self._ledger(kept, tf)
        self._choose(kept, tf, hag)
        if N_FIX:
            self._attend(kept, tf)
        if N_DEBUG and len(self.frame_log) < 1600:
            self.frame_log.append(dict(t=round(tf, 2), eye=[round(float(v), 2) for v in pose.eye], hag=round(hag, 1),
                                       heading=round(float(math.degrees(math.atan2(pose.fwd[0], pose.fwd[1]))), 1),
                                       tilt=round(float(math.degrees(math.asin(pose.fwd[2]))), 1), stage=self.stage,
                                       focus=None if self.focus is None else self.focus["tid"], hole=self.hole is not None,
                                       dets=[[o["c"], round(o["s"], 2)] + [round(v, 1) for v in o["box"]]
                                             + [round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1), round(o["r"], 1),
                                                o["tr"]["id"] if o["tr"] else -1, round(o["other"], 2), o["why"],
                                                round(o["hm"], 2), round(o["inb"], 1), round(o["in_lo"], 1), round(o["in_hi"], 1)] for o in kept]))

    def _associate(self, seen, tf):
        """Follow each figure from frame to frame: a track is one figure seen again within a few seconds, a step away."""
        if N_TRK:
            return self._associate2(seen, tf)
        live = [tr for tr in self.tracks if not tr["dead"]]
        pairs = []
        for i, o in enumerate(seen):
            for k, tr in enumerate(live):
                dt = max(0.0, tf - tr["t"])
                at = tr["xy"] + tr["vel"] * dt if dt <= N_CHAIN_S else tr["xy"]
                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                e = o["xy"] - at
                al = abs(float(e @ o["g"]))
                ac = abs(float(e[0] * o["g"][1] - e[1] * o["g"][0]))
                if al <= gate and ac <= N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + N_GATE_V * dt:
                    pairs.append((math.hypot(ac / (0.3 + 0.004 * o["r"]), al / (1.0 + 0.015 * o["r"])), i, k))
        pairs.sort()
        used_o, used_t = set(), set()
        for d, i, k in pairs:
            if i in used_o or k in used_t:
                continue
            used_o.add(i)
            used_t.add(k)
            tr, o = live[k], seen[i]
            dt = tf - tr["t"]
            step = float(np.hypot(*(o["xy"] - tr["xy"])))
            if dt > N_CHAIN_S:
                tr["trail"] = []
                tr["vel"] = np.zeros(2)
            elif dt > 0.2:
                v = (o["xy"] - tr["xy"]) / dt
                sp = float(np.hypot(*v))
                if sp > 7.0:
                    v = v * (7.0 / sp)
                tr["vel"] = 0.5 * (tr["vel"] + v)
            e = o["xy"] - tr["xy"]
            if (dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt
                    or abs(float(e[0] * o["g"][1] - e[1] * o["g"][0])) > N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + 2.2 * dt):
                tr["entry"] = False                 # not followed without a break: no longer known to have come in
                if tr.get("notmen"):
                    tr["notmen"] = set()
                if N_REARM:
                    tr["out_n"] = 0
            tr["xy"] = o["xy"].copy()
            tr["t"] = tf
            tr["trail"].append((tf, o["xy"].copy()))
            del tr["trail"][:-12]
            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in used_o:
                continue
            tr = dict(id=self.next_id, xy=o["xy"].copy(), t=tf, born=tf, trail=[(tf, o["xy"].copy())], vel=np.zeros(2), hits=0,
                      tall=0, sum_p=0.0, sum_d=0.0, best=0.0, reported=False, rep_t=None, dead=False, man=None,
                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, rec=[], lo_now=-9.0, lo_prev=-9.0)
            self.next_id += 1
            self._evidence(tr, o)
            self.tracks.append(tr)
            o["tr"] = tr
        for tr in self.tracks:
            if not tr["dead"] and tf - tr["t"] > (N_CHAIN_S if tr["reported"] else N_TRACK_GAP_S):
                tr["dead"] = True
        if len(self.tracks) > 400:
            self.tracks = [tr for tr in self.tracks if not tr["dead"]]

    @staticmethod
    def _best_joining(cost, dets, trks):
        """The cheapest joining of some detections to some tracks (each at most once), most joined first. Worked out
        over the sets of tracks already taken, so a knot of six figures and seven tracks costs a few milliseconds."""
        bit = {k: 1 << j for j, k in enumerate(trks)}
        dp = {0: (0, 0.0, ())}
        for i in dets:
            nxt = {}
            for mask, (n, neg, got) in dp.items():
                old = nxt.get(mask)
                if old is None or (n, neg) > old[:2]:
                    nxt[mask] = (n, neg, got)
                for k in trks:
                    c = cost.get((i, k))
                    if c is None or mask & bit[k]:
                        continue
                    m2 = mask | bit[k]
                    old = nxt.get(m2)
                    if old is None or (n + 1, neg - c) > old[:2]:
                        nxt[m2] = (n + 1, neg - c, got + ((i, k),))
            dp = nxt
        return dict(max(dp.values(), key=lambda v: v[:2])[2])

    @staticmethod
    def _best_joining_b(cost, dets, trks, bonus):
        """The joining of some detections to some tracks (each at most once) with the highest sum of bonus - cost."""
        bit = {k: 1 << j for j, k in enumerate(trks)}
        dp = {0: (0.0, ())}
        for i in dets:
            nxt = {}
            for mask, (val, got) in dp.items():
                old = nxt.get(mask)
                if old is None or val > old[0]:
                    nxt[mask] = (val, got)
                for k in trks:
                    c = cost.get((i, k))
                    if c is None or mask & bit[k] or c >= bonus[k]:
                        continue
                    m2 = mask | bit[k]
                    v2 = val + bonus[k] - c
                    old = nxt.get(m2)
                    if old is None or v2 > old[0]:
                        nxt[m2] = (v2, got + ((i, k),))
            dp = nxt
        return dict(max(dp.values(), key=lambda v: v[0])[1])

    def _forecast(self, tr, tf):
        dt = max(0.0, tf - tr["t"])
        return tr["xy"] + tr["vel"] * min(dt, N_COAST_S)

    def _associate2(self, seen, tf):
        """The joint tracker: every track is looked for where its own speed would have taken it, and the frame's
        figures are joined to the tracks all at once, the cheapest way."""
        live = [tr for tr in self.tracks if not tr["dead"]]
        cost = {}
        for i, o in enumerate(seen):
            for k, tr in enumerate(live):
                dt = max(0.0, tf - tr["t"])
                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                e = o["xy"] - self._forecast(tr, tf)
                al = abs(float(e @ o["g"]))
                ac = abs(float(e[0] * o["g"][1] - e[1] * o["g"][0]))
                if al <= gate and ac <= N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + N_GATE_V * dt:
                    cost[(i, k)] = math.hypot(ac / (0.3 + 0.004 * o["r"]), al / (1.0 + 0.015 * o["r"]))
        # the joining is worked out one knot of figures and tracks at a time
        join = {}
        todo_o = set(i for i, _k in cost)
        while todo_o:
            dets, trks, edge = [todo_o.pop()], [], None
            grew = True
            while grew:
                grew = False
                for (i, k) in cost:
                    if i in dets and k not in trks:
                        trks.append(k)
                        grew = True
                    if k in trks and i not in dets:
                        dets.append(i)
                        todo_o.discard(i)
                        grew = True
            if N_JOIN_B > 0.0:
                bonus = {k: (N_JOIN_B_REP if (N_JOIN_B_REP >= 0.0 and live[k]["reported"]) else N_JOIN_B) for k in trks}
            if len(dets) <= 6 and len(trks) <= 7:
                if N_JOIN_B > 0.0:
                    join.update(self._best_joining_b(cost, sorted(dets), sorted(trks), bonus))
                else:
                    join.update(self._best_joining(cost, sorted(dets), sorted(trks)))
            else:
                used = set()
                for c, i, k in sorted((c, i, k) for (i, k), c in cost.items() if i in dets):
                    if N_JOIN_B > 0.0 and c >= bonus[k]:
                        continue
                    if i not in join and k not in used:
                        join[i] = k
                        used.add(k)
        taken = set(join.values())
        for i, k in join.items():
            tr, o = live[k], seen[i]
            # another track that would have had this figure, and has none: one man behind the other
            rivals = [k2 for k2 in range(len(live)) if k2 != k and k2 not in taken and (i, k2) in cost
                      and tf - live[k2]["t"] <= N_MIX_KEEP_S]
            dt = tf - tr["t"]
            step = float(np.hypot(*(o["xy"] - tr["xy"])))
            e = o["xy"] - tr["xy"]
            broken = (dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt
                      or abs(float(e[0] * o["g"][1] - e[1] * o["g"][0])) > N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + 2.2 * dt)
            if rivals:
                for k2 in rivals:
                    live[k2]["mix"] = tf
                    live[k2]["mix_with"] = tr["id"]
                tr["mix"] = tf
                if any(live[k2]["hits"] >= N_MIXED_HITS and live[k2]["sum_p"] > 2.0 * live[k2]["sum_d"]
                       and tf - live[k2]["t"] <= N_MIXED_S for k2 in rivals):
                    o["mixed"] = True              # two men in one box: whom a report of it would count for is not known
            # out of a meeting: was there enough to choose between the two ways of joining?
            was = tr.get("mix")
            if was is not None and not rivals and tf - was <= N_MIX_KEEP_S and tr.get("mix_open", True):
                other = [(i2, k2) for i2, k2 in join.items() if k2 != k and live[k2].get("mix") is not None
                         and tf - live[k2]["mix"] <= N_MIX_KEEP_S and (i, k2) in cost and (i2, k) in cost]
                if other:
                    i2, k2 = other[0]
                    margin = cost[(i, k2)] + cost[(i2, k)] - cost[(i, k)] - cost[(i2, k2)]
                    for t2 in (tr, live[k2]):
                        t2["mix_open"] = False
                        t2["mix_n"] = t2.get("mix_n", 0) + 1
                        if margin < N_MIX_MARGIN:
                            t2["unsure"] = tf
                            if not t2["reported"]:
                                t2["entry"] = False
                                t2["notmen"] = set()
                                if N_REARM:
                                    t2["out_n"] = 0
            if rivals:
                tr["mix_open"] = True
            if broken and not rivals and (was is None or tf - was > N_MIX_KEEP_S):
                tr["entry"] = False
                if tr.get("notmen"):
                    tr["notmen"] = set()
                if N_REARM:
                    tr["out_n"] = 0
            tr["xy"] = o["xy"].copy()
            tr["t"] = tf
            if dt > N_COAST_S:
                tr["trail"] = []
            tr["trail"].append((tf, o["xy"].copy()))
            del tr["trail"][:-12]
            if not rivals:
                # its speed: the straight line through the last seconds of its trail
                pts = [(t0, p) for t0, p in tr["trail"] if tf - t0 <= N_VEL_S]
                if len(pts) >= 3 and pts[-1][0] - pts[0][0] >= 0.9:
                    ts = np.array([t0 for t0, _p in pts]) - tf
                    ps = np.asarray([p for _t0, p in pts])
                    tm = ts - ts.mean()
                    v = (tm[:, None] * (ps - ps.mean(axis=0))).sum(axis=0) / max(1e-6, float((tm * tm).sum()))
                    sp = float(np.hypot(*v))
                    tr["vel"] = v if sp <= N_VEL_MAX else np.zeros(2)
                else:
                    tr["vel"] = np.zeros(2)
            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in join:
                continue
            tr = dict(id=self.next_id, xy=o["xy"].copy(), t=tf, born=tf, trail=[(tf, o["xy"].copy())], vel=np.zeros(2), hits=0,
                      tall=0, sum_p=0.0, sum_d=0.0, best=0.0, reported=False, rep_t=None, dead=False, man=None,
                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, rec=[], lo_now=-9.0, lo_prev=-9.0)
            self.next_id += 1
            self._evidence(tr, o)
            self.tracks.append(tr)
            o["tr"] = tr
        for tr in self.tracks:
            if tr["dead"]:
                continue
            keep = N_CHAIN_S if tr["reported"] else N_TRACK_GAP_S
            if tr.get("mix") is not None and tf - tr["mix"] <= 1.1:
                keep = max(keep, N_MIX_KEEP_S)
            if tf - tr["t"] > keep:
                tr["dead"] = True
        if len(self.tracks) > 400:
            self.tracks = [tr for tr in self.tracks if not tr["dead"]]

    @staticmethod
    def _evidence(tr, o):
        p, d = o["p"], o["d"]
        tr["sum_p"] += p
        tr["sum_d"] += d
        tr["inb"] = o["inb"]
        if p >= 0.5 and p > d:
            tr["hits"] += 1
        if p >= N_SURE_P and d <= 0.1 and o["hm"] >= N_TALL_M:
            tr["tall"] += 1
        if p >= 0.4 and p > d and (o["inb"] <= -N_OUT_MID if N_OUT_MID > 0.0 else o["in_hi"] <= -N_OUT_M):
            tr["out_n"] += 1
            if N_REARM and not tr["entry"] and not tr["reported"]:
                tr["entry"], tr["out_n"], tr["born_in"] = True, 1, o["inb"]
        if o["c"] == 0 and o["s"] >= N_REP_LO - 0.05:
            tr["near_sure"] = tr.get("near_sure", 0) + 1
        tr["rec"].append((p, d))
        del tr["rec"][:-6]
        tr["lo_prev"], tr["lo_now"] = tr["lo_now"], o["in_lo"]
        tr["mid_prev"], tr["mid_now"] = tr.get("mid_now", -9.0), o["inb"]
        tr["best"] = max(tr["best"], p)

    @staticmethod
    def _slow(tr):
        """Followed long enough to know this figure is walking, not running."""
        trail = tr["trail"]
        if len(trail) < 3 or trail[-1][0] - trail[0][0] < N_SLOW_S:
            return False
        k = 0
        while trail[-1][0] - trail[k + 1][0] >= N_SLOW_S:
            k += 1
        return float(np.hypot(*(trail[-1][1] - trail[k][1]))) / (trail[-1][0] - trail[k][0]) < N_SLOW_MPS

    def _ledger(self, seen, tf):
        """Keep each reported man's place while he is followed frame to frame; take him up again where he stood."""
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["man"] is None or o["p"] < 0.3 or o["p"] <= o["d"]:
                continue
            M = self.men[tr["man"]]
            dt = tf - M["t"]
            if dt <= N_CHAIN_S and float(np.hypot(*(o["xy"] - M["xy"]))) <= N_GATE_M + N_GATE_R * o["r"] + 2.5 * dt:
                M["xy"], M["t"] = o["xy"].copy(), tf
                if o["p"] >= N_SURE_P and o["p"] > 2.0 * o["d"]:
                    M["seen"] = self.frame_id
        for M in self.men:
            if M["tid"] is not None and self._track(M["tid"]) is None:
                M["tid"] = None
        if N_COVIS:
            known = [o for o in seen if o["tr"] is not None and o["tr"]["reported"] and o["tr"]["man"] is not None
                     and o["p"] >= 0.5 and o["p"] > 2.0 * o["d"] and (N_COVIS >= 2 or not o["tr"].get("again"))]
            for q in seen:
                tr = q["tr"]
                if tr is None or tr["reported"] or q["p"] < 0.4 or q["p"] <= q["d"]:
                    continue
                for o in known:
                    a, b = o["box"], q["box"]
                    if max(a[0], b[0]) - min(a[2], b[2]) >= N_COVIS_GAP_PX or max(a[1], b[1]) - min(a[3], b[3]) >= N_COVIS_GAP_PX:
                        tr.setdefault("notmen", set()).add(o["tr"]["man"])
        # a reported man lost from sight, and a sure figure standing where he stood with nobody else about: him
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or o["p"] < 0.7 or o["d"] > 0.1 or tr["out_n"] > 0:
                continue
            near = [M for M in self.men if M["tid"] is None
                    and float(np.hypot(*(o["xy"] - M["xy"]))) <= 2.5 + 0.02 * o["r"] + 0.3 * min(20.0, tf - M["t"])]
            if len(near) != 1:
                continue
            if any(q is not o and q["p"] >= 0.3 and float(np.hypot(*(q["xy"] - o["xy"]))) <= 8.0 for q in seen):
                continue
            M = near[0]
            tr["reported"], tr["rep_t"], tr["man"] = True, M["rep_t"], M["id"]
            tr["again"] = True
            M["tid"] = tr["id"]
            if N_AGREF and float(np.hypot(*(o["xy"] - M["xy"]))) <= N_AGREF_M:
                M["xy"], M["t"] = o["xy"].copy(), tf
                M["seen"] = self.frame_id
            self.log.append(dict(t=round(tf, 1), what="again", man=M["id"], track=tr["id"]))

    def _explained(self, tr, xy, r, tf):
        """Whether a reported man can be the figure at xy: one not in this frame elsewhere, near enough to have walked
        here (or run, unless the figure has been followed walking)."""
        v = N_V_WALK if self._slow(tr) else N_V_RUN
        notmen = tr.get("notmen") or ()
        for M in self.men:
            if M["tid"] == tr["id"]:
                return True
            if M["seen"] == self.frame_id or M["id"] in notmen:
                continue
            if float(np.hypot(*(xy - M["xy"]))) <= N_REACH_M + N_REACH_R * r + v * max(0.0, tf - M["t"]):
                return True
        return False

    def _one_more(self, o, seen, tf):
        """More sure standing figures in this frame than reported men who can be among them, and this one came in at
        the fence: a new man."""
        tr = o["tr"]
        if not (tr["entry"] and tr["born_in"] <= 3.0):
            return False
        figs = [q for q in seen if q["tr"] is not None
                and ((q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0)
                     or (N_ONEM and q["tr"]["reported"] and q["tr"]["man"] is not None and max(q["p"], q["d"]) >= 0.4))
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
        if o not in figs:
            return False
        can = set()
        for q in figs:
            for M in self.men:
                if float(np.hypot(*(q["xy"] - M["xy"]))) <= N_REACH_M + N_REACH_R * q["r"] + N_V_RUN * max(0.0, tf - M["t"]):
                    can.add(M["id"])
        if len(figs) <= len(can):
            return False
        # the others must not be likelier the new one: none of them fence-born and unreported
        return not any(q is not o and not q["tr"]["reported"] and q["tr"]["entry"] and q["tr"]["born_in"] <= 3.0
                       and q["tr"]["born"] > tr["born"] for q in figs)

    def _count_pick(self, o, seen, tf):
        """More clean sure figures in this frame than reported men who can be among them: that many of the figures
        not yet reported are new men, and they are the ones furthest from where those reported men last stood."""
        figs = [q for q in seen if q["tr"] is not None
                and ((q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0)
                     or (q["tr"]["reported"] and q["tr"]["man"] is not None and max(q["p"], q["d"]) >= 0.4))
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
        if not any(q is o for q in figs):
            return False
        unrep = [q for q in figs if not q["tr"]["reported"]]
        here = set(q["tr"]["man"] for q in figs if q["tr"]["reported"] and q["tr"]["man"] is not None)
        can = [M for M in self.men if M["id"] not in here and M["seen"] != self.frame_id
               and any(float(np.hypot(*(q["xy"] - M["xy"]))) <= N_REACH_M + N_REACH_R * q["r"] + N_V_RUN * max(0.0, tf - M["t"])
                       for q in unrep)]
        extra = len(unrep) - len(can)
        if extra <= 0 or not can:
            return False

        def near(q):
            return min(float(np.hypot(*(q["xy"] - M["xy"]))) for M in can)

        order = sorted(unrep, key=near, reverse=True)
        k = next(i for i, q in enumerate(order) if q is o)
        if k >= extra:
            return False
        return extra >= len(order) or near(o) - near(order[extra]) >= N_COUNT_M

    @staticmethod
    def _doglike(tr):
        """Too often found a dog. A figure followed in from outside the fence is judged on its last few frames only:
        a man waiting his turn outside crouches, and a crouching man is often taken for a dog."""
        if tr["entry"] and tr["out_n"] >= 2:
            return sum(d for _p, d in tr["rec"]) > N_DOG_SHARE * sum(p for p, _d in tr["rec"])
        return tr["sum_d"] > N_DOG_SHARE * tr["sum_p"]

    def _choose(self, seen, tf, hag):
        cands = []
        if N_HEAD:
            sure = [o for o in seen if o["c"] == 0 and o["s"] >= N_HEAD_S and o["d"] <= 0.1 and o["inb"] >= 1.0]
            n_now = sum(1 for o in sure if not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen))
            if n_now > self.n_head:
                self.n_head = n_now
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or o["c"] != 0:
                continue
            x0, y0, x1, y1 = o["box"]
            if o["s"] < N_REP and not (o["s"] >= N_REP_LO and tr.get("near_sure", 0) > N_REP_LO_HITS):
                why = "score"
            elif y1 - y0 < N_MIN_PX:
                why = "small"
            elif x0 < 3 or y0 < 3 or x1 > N_W - 3 or y1 > N_H - 3:
                why = "edge"
            elif tr["hits"] < N_HITS:
                why = "hits"
            elif self._doglike(tr) or o["d"] > 0.1:
                why = "dog"
            elif o["hm"] < N_TALL_M or tr["tall"] < N_TALL_HITS:
                why = "short"
            elif o["hm"] > N_MAX_MAN_M or (x1 - x0) * N_PIX * o["r"] > N_MAX_WIDE_M:
                why = "big"
            elif ((o["inb"] < N_IN_MID or tr.get("mid_prev", -9.0) < 0.5 * N_IN_MID) if N_IN_MID > 0.0
                  else (o["in_lo"] < N_INSIDE_M or tr["lo_prev"] < 0.0)):
                why = "fence"                       # not surely inside, on this frame and the one before
            elif float(np.hypot(*o["xy"])) < DOCK_EXCLUDE_M:
                why = "dock"
            elif not 8.0 <= hag <= 23.0:
                why = "height"
            elif any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen):
                why = "crowded"
            elif o.get("mixed") and N_TRK >= 1 and N_MIXED_HOLD:
                why = "mixed"
            elif tr["entry"] and tr["out_n"] >= 2:
                why = None                          # followed in from outside the fence: a new man
                o["proof"] = "entry"
            elif self._explained(tr, o["xy"], o["r"], tf) and not self._one_more(o, seen, tf):
                why = "held"
                if N_COUNT and self._count_pick(o, seen, tf):
                    why = None
                    o["proof"] = "count"
            else:
                why = None
                o["proof"] = "apart"
            if why is None and N_HEAD and len(self.men) >= self.n_head and not (o.get("proof") or "").startswith("entry"):
                why = "head"
            o["why"] = why
            if why is None:
                cands.append((o["r"], id(o), o))
                if tr.get("ready") is None:
                    tr["ready"] = tf
        cands.sort()
        if not N_SYNC:
            self.queue = [(self.frame_id, o) for _r, _i, o in cands[:2]]
            return
        # v209. Every figure of this frame that is a man, reported or not, and the groups they stand in.
        men = [o for o in seen if o["tr"] is not None and o["c"] == 0 and o["p"] >= 0.35 and o["p"] > o["d"]
               and not self._doglike(o["tr"])]
        lately = [tr for tr in self.tracks if not tr["dead"] and not tr["reported"] and tr["hits"] >= 2 and tr["sum_p"] > 2.0 * tr["sum_d"]
                  and 0.0 < tf - tr["t"] <= N_SYNC_GAP_S and not any(o["tr"] is tr for o in seen)]

        def group(o):
            grp, edge = [o], [o]
            while edge:
                e = edge.pop()
                for q in men:
                    if not any(q is z for z in grp) and float(np.hypot(*(q["xy"] - e["xy"]))) <= N_GROUP_M:
                        grp.append(q)
                        edge.append(q)
            return grp

        queue, rest = [], None
        if self.rest is not None:
            # the rest of a group begun on the last frame: as many figures as then, taken in their order across the
            # picture (which the tracks' swapping does not change); the ones further along are not yet reported
            fid, n_done, size, where = self.rest
            self.rest = None
            if fid == self.frame_id - 1:
                seed = next((o for o in men if float(np.hypot(*(o["xy"] - where))) <= N_GROUP_M), None)
                grp = sorted(group(seed), key=lambda q: q["box"][0]) if seed is not None else []
                todo = grp[n_done:]
                if len(grp) == size and todo and all(self._fit(q, seen, hag) for q in todo):
                    for q in todo[:2]:
                        q["why"], q["proof"], q["force"] = None, "together", True
                    queue = todo[:2]
                    for q in grp[:n_done]:
                        q["tr"]["reported"] = True      # whatever the tracks did, the first ones are reported
                    if len(todo) > 2:
                        rest = (self.frame_id, n_done + 2, size, where)
        if not queue:
            for _r, _i, o in cands:
                grp = group(o)
                hidden = any(float(np.hypot(*(tr["xy"] - q["xy"]))) <= N_GROUP_M for tr in lately for q in grp)
                if len(grp) == 1 and not hidden:
                    queue = [o]                              # a man alone: as before
                    break
                mixed = any(q["tr"]["reported"] for q in grp)
                if not mixed and not hidden and all(q.get("why") is None for q in grp):
                    grp.sort(key=lambda q: q["box"][0])
                    for q in grp[:2]:
                        q["proof"] = "together"
                    queue = grp[:2]
                    if len(grp) > 2:
                        rest = (self.frame_id, 2, len(grp), np.mean(np.asarray([q["xy"] for q in grp]), axis=0))
                    break
                if tf - o["tr"]["ready"] > N_SYNC_WAIT_S:
                    queue = [o]                              # waited long enough for the others
                    o["proof"] = (o.get("proof") or "") + "+late"
                    break
                if N_NOWAIT and mixed and not hidden and self._beside(o, grp):
                    queue = [o]                              # none of the reported men he stands with: no frame to wait for
                    o["proof"] = (o.get("proof") or "") + "+beside"
                    break
                o["why"] = "wait"
        self.rest = rest
        if N_CREW_SIDE and N_CREW and self.men and self.stage == "lighthouse":
            queued = {id(o) for o in queue}
            base = None
            for o in seen:
                tr = o["tr"]
                if tr is None or tr["reported"] or o["c"] != 0:
                    continue
                if id(o) in queued:
                    tr["stuck"] = None
                elif o.get("why") in ("mixed", "crowded", "held", "wait", "big"):
                    if tr.get("stuck") is None:
                        tr["stuck"] = tf
                    elif tf - tr["stuck"] >= N_CS_WAIT_S and self.side_req is None:
                        base = self._crew_base() if base is None else base
                        if float(np.min(np.hypot(*(base - o["xy"]).T))) <= N_CREW_R_M:
                            self.side_req = tf
        self.queue = [(self.frame_id, o) for o in queue]

    def _beside(self, o, grp):
        """Every reported man of the group is a followed, sure figure of this frame and stands apart from this one in
        the picture, and nobody else of the group is still to come: he is none of them."""
        if N_NOWAIT < 2 and not (o.get("proof") or "").startswith("entry"):
            return False
        a = o["box"]
        for q in grp:
            if q is o:
                continue
            tr = q["tr"]
            if not tr["reported"]:
                continue
            b = q["box"]
            if tr["man"] is None or tr.get("again") or q["p"] < 0.5 or q["p"] <= 2.0 * q["d"]:
                return False
            if max(a[0], b[0]) - min(a[2], b[2]) < N_COVIS_GAP_PX and max(a[1], b[1]) - min(a[3], b[3]) < N_COVIS_GAP_PX:
                return False
        return True

    def _fit(self, o, seen, hag):
        """A box fit to report as it stands on this frame (what the track behind it has shown aside)."""
        x0, y0, x1, y1 = o["box"]
        return (o["s"] >= N_REP_LO and y1 - y0 >= N_MIN_PX and not (x0 < 3 or y0 < 3 or x1 > N_W - 3 or y1 > N_H - 3)
                and o["d"] <= 0.1 and N_TALL_M <= o["hm"] <= N_MAX_MAN_M and (x1 - x0) * N_PIX * o["r"] <= N_MAX_WIDE_M
                and (o["inb"] >= N_IN_MID if N_IN_MID > 0.0 else o["in_lo"] >= N_INSIDE_M)
                and float(np.hypot(*o["xy"])) >= DOCK_EXCLUDE_M and 8.0 <= hag <= 23.0
                and not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen)
                and not (o.get("mixed") and N_TRK >= 1 and N_MIXED_HOLD))

    def _attend(self, seen, tf):
        """Choose what the camera is held on: men at the fence first (the way in is then watched until the whole crew
        is through), else a figure that may be a man not yet reported, for a few seconds."""
        self.cool = [(xy, until) for xy, until in self.cool if until > tf]
        if self.hole is not None:
            H = self.hole
            if any(o["p"] >= 0.5 and o["p"] > o["d"] and float(np.hypot(*(o["xy"] - H["xy"]))) <= 25.0 and o["inb"] <= N_FENCE_HI
                   for o in seen):
                H["fresh"] = tf
            if H["entered"] == 0 and tf - H["fresh"] > 25.0:
                self.cool.append((H["xy"].copy(), tf + 60.0))
                self.log.append(dict(t=round(tf, 1), what="hole dropped"))
                self.hole = None
            elif tf > H["until"] and tf - H["fresh"] > 3.0:
                self.log.append(dict(t=round(tf, 1), what="hole done", entered=H["entered"]))
                self.hole = None
            return
        F = self.focus
        if F is not None:
            tr = self._track(F["tid"])
            o = next((q for q in seen if q["tr"] is tr), None) if tr is not None else None
            done = None
            if tr is None or tf - tr["t"] > 2.5:
                done = "lost"
            elif tr["reported"]:
                if F.get("linger") is None:
                    F["linger"] = tf + 2.0
                if tf > F["linger"]:
                    done = "reported"
            elif o is not None and o["d"] > o["p"]:
                done = "dog"
            elif tr["sum_d"] > 0.5 * tr["sum_p"] and tr["hits"] < 2:
                done = "dog"
            elif F["kind"] == "man" and tf - F["since"] > N_FIX_S:
                done = "time"
            elif F["kind"] == "fence" and tf - F["since"] > 50.0:
                done = "time"
            elif F["kind"] == "man" and not tr["entry"] and self._explained(tr, tr["xy"], 0.0, tf) and tf - F["since"] > 1.5:
                done = "held"
            if done is None and self.stage == "lighthouse" and F["kind"] == "fence" and tr["hits"] >= 3 and tr["sum_p"] > 3.0 * tr["sum_d"]:
                # men at the fence: watch their way in until the whole crew, and a second group, is through
                k = int(np.argmin(np.hypot(*(self.ring - tr["xy"]).T)))
                at = self._fence_point(tr["xy"])
                inward = self.ring[k] - at
                inward = inward / max(1e-6, float(np.hypot(*inward)))
                self.hole = dict(xy=at, t0=tr["born"], fresh=tf, until=min(tr["born"] + N_STARE_S, N_LOOP_T), entered=0)
                self.hole["in"] = at + inward * 4.0
                self.focus = None
                self.log.append(dict(t=round(tf, 1), what="hole", xy=[round(float(v), 1) for v in at], track=tr["id"]))
                return
            if done is not None:
                if done in ("dog", "time", "held") and tr is not None:
                    tr["cool"] = tf + N_FIX_COOL_S
                    self.cool.append((tr["xy"].copy(), tf + N_FIX_COOL_S))
                if N_DEBUG:
                    self.log.append(dict(t=round(tf, 1), what="look end", why=done, track=F["tid"], s=round(tf - F["since"], 1)))
                self.focus = None
            else:
                return
        best = None
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or tr["cool"] > tf or o["p"] <= o["d"]:
                continue
            fence = N_FENCE_LO <= o["inb"] <= N_FENCE_HI
            if o["p"] < (0.4 if fence else 0.5):
                continue
            if o["p"] < 0.8 and any(float(np.hypot(*(o["xy"] - xy))) <= N_FIX_COOL_M for xy, _u in self.cool):
                continue
            if not fence and (o["inb"] < N_FENCE_LO or self._explained(tr, o["xy"], o["r"], tf)):
                continue
            if self.stage != "lighthouse" and fence and o["inb"] < 0.0:
                continue
            key = (0 if fence else 1, -o["p"])
            if best is None or key < best[0]:
                best = (key, o, "fence" if fence else "man")
        if best is not None:
            self.focus = dict(tid=best[1]["tr"]["id"], since=tf, kind=best[2], linger=None)
            if N_DEBUG:
                self.log.append(dict(t=round(tf, 1), what="look", track=self.focus["tid"], kind=best[2], p=round(best[1]["p"], 2),
                                     inb=round(best[1]["inb"], 1), r=round(best[1]["r"], 1)))

    def _fence_point(self, xy):
        """The point of the fence line nearest a place."""
        f = self.fence
        best, at = None, np.asarray(xy, dtype=np.float64)
        for a, b in zip(f, np.roll(f, -1, axis=0)):
            ab = b - a
            u = min(1.0, max(0.0, float((xy - a) @ ab) / max(1e-9, float(ab @ ab))))
            q = a + ab * u
            d = float(np.hypot(*(q - xy)))
            if best is None or d < best:
                best, at = d, q
        return at

    def _report(self, action, state, t):
        if not self.queue:
            return
        fid, o = self.queue[0]
        if fid != self.frame_id or float(state[FRAME_AGE]) > N_REPORT_AGE:
            self.queue = []
            return
        if self.held[REPORT] > 0.5 or self.reports >= MAX_REPORTS:
            return
        self.queue.pop(0)
        tr = o["tr"]
        if tr["reported"] and not o.get("force"):
            return
        x0, y0, x1, y1 = o["box"]
        x0, y0, x1, y1 = max(0.0, x0), max(0.0, y0), min(float(N_W), x1), min(float(N_H), y1)
        action[REPORT] = 1.0
        action[REPORT_CLASS] = 0.0
        action[REPORT_IMAGE] = 0.0
        action[REPORT_BOX] = ((x0 + x1) / 2.0 / N_W, (y0 + y1) / 2.0 / N_H, (x1 - x0) / N_W, (y1 - y0) / N_H)
        M = dict(id=len(self.men), t=self.tf, xy=o["xy"].copy(), tid=tr["id"], seen=self.frame_id, rep_t=t)
        self.men.append(M)
        tr["reported"], tr["rep_t"], tr["man"] = True, t, M["id"]
        self.reports += 1
        if self.hole is not None and float(np.hypot(*(o["xy"] - self.hole["xy"]))) <= 25.0:
            self.hole["entered"] += 1
        self.log.append(dict(t=round(t, 1), what="report", id=tr["id"], s=round(o["s"], 2), r=round(o["r"], 1),
                             xy=[round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1)], box=[round(v, 1) for v in o["box"]],
                             hits=tr["hits"], tall=tr["tall"], hm=round(o["hm"], 2), proof=o.get("proof"), out_n=tr["out_n"],
                             stage=self.stage, inside=round(o["inb"], 1), hole=self.hole is not None))


class DroneFlightController:
    """By day the patrol of v151; at night the new patrol, handed the drone as soon as the night is known."""

    def __init__(self):
        self.legacy = LegacyController()
        try:
            self.night = NightPatrol(self.legacy) if N200 else None
        except Exception:  # noqa: BLE001
            self.night = None
        self.reset()

    def reset(self):
        self.legacy.reset()
        if self.night is not None:
            self.night.reset()
        self.mode = None
        self.last_key = None
        self.last_action = None

    def act(self, observation):
        if self.mode != "night":
            action = self.legacy.act(observation)
            if self.mode is None and self.legacy.day is not None:
                self.mode = "legacy"
                if (self.legacy.day is False or N_ALWAYS) and self.night is not None:
                    try:
                        if self.night.start():
                            self.mode = "night"
                    except Exception:  # noqa: BLE001
                        self.mode = "legacy"
            return action
        try:
            key = np.asarray(observation["state"]).tobytes()
        except Exception:  # noqa: BLE001
            key = None
        if key is not None and key == self.last_key and self.last_action is not None:
            return self.last_action.copy()
        try:
            action = self.night.act(observation)
        except Exception:  # noqa: BLE001 - never crash a patrol: hover, press nothing new
            action = np.zeros(ACTION_DIM, dtype=np.float32)
            action[THERMAL] = 1.0
            action[NIGHT_MODE] = 1.0
        action = np.nan_to_num(np.asarray(action, dtype=np.float32))
        if self.night.handback:
            self.mode = "legacy"                   # not a dark night: the legacy patrol flies on from here
            self.legacy.held = action.copy()
            self.last_key = self.last_action = None
            return action
        self.last_key, self.last_action = key, action.copy()
        return action
