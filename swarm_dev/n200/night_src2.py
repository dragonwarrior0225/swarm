

# ================================================================================================ v200: the night patrol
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
N_OVERLAP_M = float(os.environ.get("SP_N_OVERLAP", 40.0))      # the loop goes on this far past its start
N_DIR = int(os.environ.get("SP_N_DIR", 1))
N_CAND = float(os.environ.get("SP_N_CAND", 0.3))               # a detection this sure is tracked
N_REP = float(os.environ.get("SP_N_REP", 0.8))                 # ... and this sure, on the frame itself, is reported
N_HITS = int(os.environ.get("SP_N_HITS", 2))                   # after this many frames found him a person
N_MIN_PX = float(os.environ.get("SP_N_MIN_PX", 14.0))          # box height on the reported frame
N_MIN_MAN_M = float(os.environ.get("SP_N_MIN_MAN", 0.9))       # ... and his height there in metres (a dog is 0.6)
N_INSIDE_M = float(os.environ.get("SP_N_INSIDE", 1.5))         # inside the fence by this much, plus N_INSIDE_R per metre away
N_INSIDE_R = float(os.environ.get("SP_N_INSIDE_R", 0.03))
N_REPORT_AGE = 0.33                                            # a report is pressed only while its frame is this fresh
N_GATE_M, N_GATE_R, N_GATE_V, N_GATE_MAX = 2.5, 0.04, 2.2, float(os.environ.get("SP_N_GATE_MAX", 18.0))
N_WALK_MPS, N_REACH_M, N_REACH_MAX = 1.2, 3.0, float(os.environ.get("SP_N_REACH_MAX", 45.0))
N_RUN_MPS, N_RUN_S = 5.5, 15.0
N_GONE_FRAMES = int(os.environ.get("SP_N_GONE", 4))            # a reported man not found where he was in this many frames has moved
N_HOME_MARGIN_S = float(os.environ.get("SP_N_HOME_S", 30.0))
N_SAFE_M = float(os.environ.get("SP_N_SAFE", 63.0))             # nobody hears the drone from further than 60 m
N_RETREAT = _flag("SP_N_RETREAT", "1")                         # lighthouse: keep this far from men at the fence, so they step in unalarmed
N_HOLD = _flag("SP_N_HOLD", "1")                               # loop: stop short of a man not yet reported, while the time lasts
N_HOLD_S = float(os.environ.get("SP_N_HOLD_S", 30.0))
N_DEBUG = _flag("SP_N_DEBUG", "0")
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
        self.hold_used = 0.0
        self.tf = 0.0

    def start(self):
        L = self.L
        if self.net.session is None or self.ring_world is None or L.fence is None or not L.park.ok:
            return False
        self.fence = np.asarray(L.fence, dtype=np.float64)
        self.ring = self.ring_world - np.asarray(L.park.off, dtype=np.float64)[None, :]
        if not bool(np.all(_clear(self.fence, self.ring, 8.0))):
            return False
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
        if phase == DOCKED:
            action[TAKE_OFF] = 0.0 if self.held[TAKE_OFF] > 0.5 else 1.0
        elif phase == FLYING:
            try:
                self._fly(state, action, t)
            except Exception:  # noqa: BLE001 - hover, and come home in time
                action[0:4] = 0.0
                if float(state[TIME_LEFT]) < 70.0:
                    action[RETURN_HOME] = 0.0 if self.held[RETURN_HOME] > 0.5 else 1.0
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
        rise = below + N_HEIGHT_M - float(state[HEIGHT])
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

    def _fly(self, state, action, t):
        xy = np.asarray(state[POSITION], dtype=np.float64)
        h = math.radians(float(state[HEADING]))
        left = float(state[TIME_LEFT])
        if self.stage == "lighthouse":
            if t >= N_LOOP_T:
                self._enter_loop(xy)
            else:
                # over the dock, turning; the camera looks far on most turns and near on the others. A crew seen at
                # the fence within earshot is given room: the lighthouse moves along the loop until it is out of it.
                if self.anchor is None:
                    self.anchor = np.zeros(2)
                if N_RETREAT:
                    self._retreat(state, xy)
                to_go = self.anchor - xy
                dist = float(np.hypot(*to_go))
                if self.anchor_idx is not None and dist > 4.0:
                    # along the loop towards the new place
                    k = int(np.argmin(np.hypot(*(self.ring - xy).T)))
                    n = len(self.ring)
                    fwd = (self.anchor_idx - k) % n
                    step = 1 if fwd <= n - fwd else -1
                    if min(fwd, n - fwd) > 2:
                        to_go = self.ring[(k + 3 * step) % n] - xy
                        dist = max(dist, 6.0)
                self._move(action, h, to_go, min(MAX_HORIZONTAL_MPS, 0.8 * dist))
                self._height(state, action, xy)
                action[3] = float(np.clip(N_LH_RATE / 90.0, -1.0, 1.0))
                self.tilt_cmd = N_LH_TILTS[int(abs(self.turned) // 360.0) % len(N_LH_TILTS)]
                return
        last = len(self.path) - 1
        if self.stage == "loop":
            window = self.path[self.idx:self.idx + 12]
            self.idx += int(np.argmin(np.hypot(*(window - xy).T)))
            back = min(self.idx, last - self.idx) * 2.0 + 25.0
            if self.idx >= last - 1 or left < back / MAX_HORIZONTAL_MPS + N_HOME_MARGIN_S:
                self.stage = "home"
                self.home_dir = -1 if self.idx <= last - self.idx else 1
            else:
                carrot = self.path[min(last, self.idx + 3)]
                d = self.path[min(last, self.idx + 4)] - self.path[max(0, self.idx - 1)]
                track = math.atan2(d[0], d[1])
                ph = (t / N_WEAVE_S) % 1.0
                tri = 4.0 * ph - 1.0 if ph < 0.5 else 3.0 - 4.0 * ph
                rate = (4.0 * N_WEAVE / N_WEAVE_S) * (1.0 if ph < 0.5 else -1.0)
                terr = (track + math.radians(N_WEAVE * tri) - h + math.pi) % (2 * math.pi) - math.pi
                action[3] = float(np.clip((rate + math.degrees(terr)) / 90.0, -1.0, 1.0))
                speed = float(self.speeds[self.idx])
                if N_HOLD and self.hold_used < N_HOLD_S and self._unsettled_ahead(state, xy):
                    speed = 0.0
                    self.hold_used += 0.1
                self._move(action, h, carrot - xy, speed)
                self._height(state, action, xy)
                self.tilt_cmd = N_TILT
                return
        # home: press return once the straight line to the dock stays inside the fence, else follow the loop round
        if _line_clear(self.fence, xy, (0.0, 0.0)):
            action[RETURN_HOME] = 0.0 if self.held[RETURN_HOME] > 0.5 else 1.0
            return
        while 0 < self.idx < last and float(np.hypot(*(self.path[self.idx] - xy))) < WAYPOINT_M:
            self.idx += self.home_dir
        to_go = self.path[self.idx] - xy
        want = math.atan2(to_go[0], to_go[1])
        err = (want - h + math.pi) % (2 * math.pi) - math.pi
        action[3] = float(np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0))
        self._move(action, h, to_go, MAX_HORIZONTAL_MPS)
        self._height(state, action, xy)
        self.tilt_cmd = N_TILT

    def _manlike(self, tr, fresh_s):
        return (not tr["dead"] and self.tf - tr["t"] <= fresh_s and (tr["hits"] >= 1 or tr["best"] >= 0.5)
                and tr["sum_p"] > tr["sum_d"])

    def _safe_ground_m(self):
        """Ground distance beyond which no man hears the drone at its height."""
        return math.sqrt(max(1.0, N_SAFE_M ** 2 - (N_HEIGHT_M - EAR_M) ** 2))

    def _retreat(self, state, xy):
        """Men at the fence (outside it, or just inside) within earshot of the lighthouse: move it out of earshot."""
        safe = self._safe_ground_m()
        men = [tr["xy"] for tr in self.tracks if not tr["reported"] and self._manlike(tr, 12.0)
               and -25.0 <= self.L._inside_by(tr["xy"]) < 4.0]
        if not men:
            return
        men = np.asarray(men, dtype=np.float64)
        near = float(np.min(np.hypot(*(men - self.anchor).T)))
        if near >= safe:
            return
        ring = self.ring
        n = len(ring)
        k0 = int(np.argmin(np.hypot(*(ring - xy).T)))
        gap = np.min(np.hypot(ring[:, None, 0] - men[None, :, 0], ring[:, None, 1] - men[None, :, 1]), axis=1)
        best = None
        for step in (1, -1):
            worst = float(np.min(np.hypot(*(men - xy).T)))
            for j in range(1, n // 2):
                k = (k0 + step * j) % n
                if gap[k] < worst - 3.0:
                    break                                   # this way round passes nearer the men
                if gap[k] >= safe + 2.0:
                    if best is None or j < best[0]:
                        best = (j, k)
                    break
        if best is None:
            # nowhere out of earshot on this side of them: as far from them as the loop gets without passing them
            far = max(range(n), key=lambda k: gap[k] if abs(((k - k0 + n // 2) % n) - n // 2) < n // 4 else -1.0)
            if gap[far] <= near + 5.0:
                return
            best = (0, far)
        self.anchor = ring[best[1]].copy()
        self.anchor_idx = best[1]
        self.log.append(dict(t=round(self.tf, 1), what="retreat", to=[round(float(v), 1) for v in self.anchor], near=round(near, 1)))

    def _unsettled_ahead(self, state, xy):
        """A man not yet reported, inside (or about to be), near enough to hear the drone soon."""
        safe = self._safe_ground_m()
        for tr in self.tracks:
            if tr["reported"] or not self._manlike(tr, 4.0):
                continue
            d = float(np.hypot(*(tr["xy"] - xy)))
            if 12.0 < d < safe and self.L._inside_by(tr["xy"]) > -3.0 and not self._blockers(tr, self.tf):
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
        if not new or int(round(state[FEED])) != 1:
            return
        self.frame_id += 1
        self.queue = []
        L = self.L
        pose = self._pose(state, age)
        tf = t - age
        self.tf = tf
        hag = float(pose.eye[2]) - float(L._ground(pose.eye[:2])[0])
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
            seen.append(dict(c=int(c), s=float(s), box=(float(x0), float(y0), float(x1), float(y1)), xy=xy, r=r,
                             dep=math.asin(min(1.0, max(0.0, -float(ray[2])))), tr=None, other=0.0))
        # one object found as both a person and a dog: keep the surer, remember the other's score
        seen.sort(key=lambda o: -o["s"])
        kept = []
        for o in seen:
            twin = next((q for q in kept if _iou(q["box"], o["box"]) > 0.45), None)
            if twin is None:
                kept.append(o)
            elif twin["c"] != o["c"]:
                twin["other"] = max(twin["other"], o["s"])
        self._associate(kept, tf)
        self._gone(pose, tf)
        self._choose(kept, tf, hag)
        if N_DEBUG and len(self.frame_log) < 1200:
            self.frame_log.append(dict(t=round(tf, 2), eye=[round(float(v), 2) for v in pose.eye], hag=round(hag, 1),
                                       heading=round(float(math.degrees(math.atan2(pose.fwd[0], pose.fwd[1]))), 1),
                                       tilt=round(float(math.degrees(math.asin(pose.fwd[2]))), 1), stage=self.stage,
                                       dets=[[o["c"], round(o["s"], 2)] + [round(v, 1) for v in o["box"]]
                                             + [round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1), round(o["r"], 1),
                                                o["tr"]["id"] if o["tr"] else -1, round(o["other"], 2)] for o in kept]))

    def _associate(self, seen, tf):
        pairs = []
        for i, o in enumerate(seen):
            for k, tr in enumerate(self.tracks):
                if tr["dead"]:
                    continue
                dt = max(0.0, tf - tr["t"])
                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                d = float(np.hypot(*(o["xy"] - tr["xy"])))
                if d <= gate:
                    pairs.append((d, i, k))
        pairs.sort()
        used_o, used_t = set(), set()
        for d, i, k in pairs:
            if i in used_o or k in used_t:
                continue
            used_o.add(i)
            used_t.add(k)
            tr, o = self.tracks[k], seen[i]
            dt = tf - tr["t"]
            tr["xy"] = o["xy"].copy() if dt > 3.0 else 0.5 * (tr["xy"] + o["xy"])
            tr["t"] = tf
            tr["trail"].append((tf, o["xy"].copy()))
            del tr["trail"][:-8]
            tr["miss"] = 0
            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in used_o:
                continue
            tr = dict(id=len(self.tracks), xy=o["xy"].copy(), t=tf, born=tf, trail=[(tf, o["xy"].copy())], hits=0,
                      sum_p=0.0, sum_d=0.0, best=0.0, reported=False, rep_t=None, dead=False, miss=0, alias=None)
            self._evidence(tr, o)
            self.tracks.append(tr)
            o["tr"] = tr
        for tr in self.tracks:
            if not tr["dead"] and not tr["reported"] and tf - tr["t"] > 40.0:
                tr["dead"] = True

    @staticmethod
    def _evidence(tr, o):
        p, d = (o["s"], o["other"]) if o["c"] == 0 else (o["other"], o["s"])
        tr["sum_p"] += p
        tr["sum_d"] += d
        if p >= 0.5:
            tr["hits"] += 1
        tr["best"] = max(tr["best"], p)

    @staticmethod
    def _speed(tr):
        trail = tr["trail"]
        if len(trail) < 3 or trail[-1][0] - trail[0][0] < 1.9:
            return 0.0
        return float(np.hypot(*(trail[-1][1] - trail[0][1]))) / (trail[-1][0] - trail[0][0])

    def _blockers(self, tr, tf):
        """Reported men, not in sight just now, who may have walked (or run) to where this track is."""
        out = []
        fast = self._speed(tr) > 3.0
        for R in self.tracks:
            if R is tr or not R["reported"] or R["dead"]:
                continue
            dt = tf - R["t"]
            if dt < 1.5:
                continue
            d = float(np.hypot(*(tr["xy"] - R["xy"])))
            reach = min(N_REACH_MAX, N_REACH_M + N_WALK_MPS * dt)
            if fast and dt <= N_RUN_S:
                reach = max(reach, 4.0 + N_RUN_MPS * dt)
            if d <= reach:
                out.append((d, R, fast))
        return sorted(out, key=lambda z: z[0])

    def _gone(self, pose, tf):
        """A reported man who is not found where he was, though the frame shows that place, has moved: the nearest
        new track within his reach is him."""
        for R in self.tracks:
            if not R["reported"] or R["dead"] or tf - R["t"] < 0.3:
                continue
            z = float(self.L._ground(R["xy"])[0]) + 0.9
            px = pose.project(np.array([R["xy"][0], R["xy"][1], z]), N_W, N_H, THERMAL_VFOV_DEG)
            rng = float(np.linalg.norm(np.array([R["xy"][0], R["xy"][1], z]) - pose.eye))
            if px is None or not (40 <= px[0] <= N_W - 40 and 40 <= px[1] <= N_H - 40) or rng > 90.0:
                continue
            R["miss"] += 1
            if R["miss"] < N_GONE_FRAMES:
                continue
            best = None
            for T in self.tracks:
                if T["reported"] or T["dead"] or tf - T["t"] > 2.0 or T["hits"] < 1:
                    continue
                for d, R2, _fast in self._blockers(T, tf):
                    if R2 is R and (best is None or d < best[0]):
                        best = (d, T)
            if best is not None:
                T = best[1]
                T["reported"], T["rep_t"], T["alias"] = True, R["rep_t"], R["id"]
                R["dead"] = True
                self.log.append(dict(t=round(tf, 1), what="moved", old=R["id"], new=T["id"], d=round(best[0], 1)))

    def _choose(self, seen, tf, hag):
        L = self.L
        cands = []
        for o in seen:
            tr = o["tr"]
            if tr is None or tr["reported"] or o["c"] != 0:
                continue
            x0, y0, x1, y1 = o["box"]
            why = None
            if o["s"] < N_REP:
                why = "score"
            elif y1 - y0 < N_MIN_PX:
                why = "small"
            elif x0 < 3 or y0 < 3 or x1 > N_W - 3 or y1 > N_H - 3:
                why = "edge"
            elif tr["hits"] < N_HITS:
                why = "hits"
            elif tr["sum_d"] > 0.5 * tr["sum_p"] or o["other"] > 0.5 * o["s"]:
                why = "dog"
            elif (y1 - y0) * N_PIX * o["r"] / max(0.3, math.cos(o["dep"])) < N_MIN_MAN_M:
                why = "short"
            elif L._inside_by(o["xy"]) < N_INSIDE_M + N_INSIDE_R * o["r"]:
                why = "fence"
            elif float(np.hypot(*o["xy"])) < DOCK_EXCLUDE_M:
                why = "dock"
            elif not 8.0 <= hag <= 23.0:
                why = "height"
            elif any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen):
                why = "crowded"
            else:
                blockers = self._blockers(tr, tf)
                if blockers:
                    why = "held"
                    d, R, fast = blockers[0]
                    if fast:
                        # a man running from where a reported man just was: him
                        tr["reported"], tr["rep_t"], tr["alias"] = True, R["rep_t"], R["id"]
                        R["dead"] = True
                        self.log.append(dict(t=round(tf, 1), what="ran", old=R["id"], new=tr["id"], d=round(d, 1)))
            o["why"] = why
            if why is None:
                cands.append((o["r"], id(o), o))
        cands.sort()
        self.queue = [(self.frame_id, o) for _r, _i, o in cands[:2]]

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
        if tr["reported"]:
            return
        x0, y0, x1, y1 = o["box"]
        x0, y0, x1, y1 = max(0.0, x0), max(0.0, y0), min(float(N_W), x1), min(float(N_H), y1)
        action[REPORT] = 1.0
        action[REPORT_CLASS] = 0.0
        action[REPORT_IMAGE] = 0.0
        action[REPORT_BOX] = ((x0 + x1) / 2.0 / N_W, (y0 + y1) / 2.0 / N_H, (x1 - x0) / N_W, (y1 - y0) / N_H)
        tr["reported"], tr["rep_t"] = True, t
        self.reports += 1
        self.log.append(dict(t=round(t, 1), what="report", id=tr["id"], s=round(o["s"], 2), r=round(o["r"], 1),
                             xy=[round(float(o["xy"][0]), 1), round(float(o["xy"][1]), 1)], box=[round(v, 1) for v in o["box"]],
                             hits=tr["hits"], stage=self.stage, inside=round(self.L._inside_by(o["xy"]), 1)))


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
                if self.legacy.day is False and self.night is not None:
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
        self.last_key, self.last_action = key, action.copy()
        return action
