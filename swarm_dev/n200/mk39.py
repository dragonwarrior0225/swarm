"""v255 = v254 + by day a LOOK BACK before a far "same man" call.
When a close-up is about to be put down as a reported man M by the look rule (or left "unsure" with M the likeliest)
and M was last seen far from here, the drone stops, turns its nose to M's last place and takes one 7x close-up of it.
A man standing there whose look is plainly M's is M's alibi: the new man cannot be him (he would have had to cross the
gap in seconds), so the new sighting is decided again without M and, if nobody else fits, reported. Nobody plainly M
there: the first call stands.
2026-12-09, 274 crew flights of the late single pass: of 13 never-reported men lost to a wrong "same man" call, 8 had
the reported man still within 6 m of his last place, against 26 of 255 right calls with ANOTHER man standing there
(who must also look like M to mislead).      python3 n200/mk39.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


# ---- constants
rep("""GATHER_OWN = _flag("SP_GOWN", "1")                               # ... and nearer to his than to any other reported man's
""", """GATHER_OWN = _flag("SP_GOWN", "1")                               # ... and nearer to his than to any other reported man's
LOOKBACK = _flag("SP_LOOKBACK", "1")                             # by day: look at a reported man's last place before a far "him again"
LB_MIN_M = float(os.environ.get("SP_LB_MIN", 16.0))              # ... when that place is this far from the new sighting
LB_NEAR_M, LB_FAR_M = float(os.environ.get("SP_LB_NEAR", 12.0)), float(os.environ.get("SP_LB_FAR", 95.0))   # ... and this far from the drone
LB_MIN_DT_S = float(os.environ.get("SP_LB_DT", 3.0))             # ... and he was last seen this long ago
LB_SAME_D = float(os.environ.get("SP_LB_D", 0.3))                # the man found there is him: a trusted look this near ...
LB_REL_D, LB_REL_MARGIN = float(os.environ.get("SP_LB_REL", 0.6)), float(os.environ.get("SP_LB_RELM", 0.3))  # ... or under this and nearer than the new man's by this
LB_RADIUS_M = float(os.environ.get("SP_LB_R", 10.0))             # ... standing this near the place
LB_TIGHT_M, LB_TIGHT_D = float(os.environ.get("SP_LB_TM", 2.5)), float(os.environ.get("SP_LB_TD", 0.7))   # ... or right on it, looking no less like him than the new man does
LB_SCORE = float(os.environ.get("SP_LB_P", 0.5))                 # ... a person scored this
LB_TOTAL = int(os.environ.get("SP_LB_TOTAL", 5))                 # look-backs a patrol at most
LB_S = float(os.environ.get("SP_LB_S", 6.0))                     # one lasts at most this long
LB_HOLD_S = float(os.environ.get("SP_LB_HOLD", 25.0))            # a track cleared this way stays "not him" this long
LB_P_MAX = float(os.environ.get("SP_LB_PMAX", 0.95))             # only when the look rule is less sure than this of "him"
LB_MIN_ZOOMS = 12
""")

# ---- state
rep("""        self.by_skipped = []
        self.main_emb = None
""", """        self.by_skipped = []
        self.main_emb = None
        self.lb = None                    # the look-back under way: dict(idx, k, n0, xy, stage, who, emb, sxy)
        self.lb_count = 0
        self.lb_log = []
        self.last_best = None
        self.feed_wh = (640, 480)
""")
rep("""        colour = feed == 0
        height, width = image.shape[:2]
        kept = []
""", """        colour = feed == 0
        height, width = image.shape[:2]
        if colour:
            self.feed_wh = (width, height)
        kept = []
""")

# ---- identity: the likeliest man is remembered; a man with an alibi is skipped
rep("""        self.last_cands = []
        self.last_vs = {}
        if not self.men:
            return None, "first"
""", """        self.last_cands = []
        self.last_vs = {}
        self.last_best = None
        if not self.men:
            return None, "first"
""")
rep("""            if k in skip:
                continue
            if self.by_looks and d_all is not None:
""", """            if k in skip:
                continue
            if LOOKBACK and self.day:
                # looked back: he stood at his own place moments ago, out of reach of here
                if self.n - tr.get("alibi_not", {}).get(k, -10 ** 9) < LB_HOLD_S * 10:
                    continue
                al = M.get("alibi")
                if al is not None and (float(np.hypot(*(al[1] - tr["xy"])))
                                       > (RUN_MPS if M.get("runner") else WALK_MPS) * (self.n - al[0]) / 10.0 + REACH_ERR_M):
                    continue
            if self.by_looks and d_all is not None:
""")
rep("""        if close:
            # this very look plainly matches a man within reach: him, whatever the means and the co-visibility say
""", """        self.last_best = best
        if close:
            # this very look plainly matches a man within reach: him, whatever the means and the co-visibility say
""")

# ---- the close-up of his last place comes back
rep("""        if not new:
            if self.n - asked > ZOOM_WAIT_DECISIONS:
                self.zoom_wait = None
            return
        self.zoom_wait = None
""", """        if not new:
            if self.n - asked > ZOOM_WAIT_DECISIONS:
                self.zoom_wait = None
                if idx == -1 and self.lb is not None:
                    self._lb_close(None, None, "no picture")
            return
        self.zoom_wait = None
        if idx == -1:
            try:
                self._lb_back(observation["zoom"], aim)
            except Exception as exc:  # noqa: BLE001
                if self.lb is not None:
                    self._lb_close(None, None, "error " + str(exc)[:80])
            return
""")
rep("""        tr = self.tracks[idx]
        best = max(near, key=lambda d: d[1]) if near else None
""", """        tr = self.tracks[idx]
        tr.pop("lb_go", None)
        best = max(near, key=lambda d: d[1]) if near else None
""")

# ---- the call that asks for a look back
rep("""            self.main_emb = emb
""", """            self.main_emb = emb
            if LOOKBACK and self.day and emb is not None:
                lb_k = self._lb_want(tr, who, why, state)
                if lb_k is not None:
                    info["lb"] = [lb_k, who, None if self.last_p is None else round(self.last_p, 3)]
                    self.lb = dict(idx=idx, k=lb_k, n0=self.n, xy=np.array(self.men[lb_k]["last_xy"], dtype=float), stage="turn",
                                   who=who, emb=emb, sxy=np.array(tr["xy"], dtype=float), zi=len(self.zoom_log))
                    self.lb_count += 1
                    tr.setdefault("lb_done", set()).add(lb_k)
                    who, why = "pending", "look back"
""")
rep("""            if who == "unsure":
                tr["unsure"] = tr.get("unsure", 0) + 1
                info["unsure"] = True
""", """            if who == "pending":
                info["pending"] = True
            elif who == "unsure":
                tr["unsure"] = tr.get("unsure", 0) + 1
                info["unsure"] = True
""")

# ---- a cleared track is looked at again at once, ahead of the others
rep("""        if self.zoom_wait is not None or self.report_req is not None or self.zooms_left <= 0:
            return False
        since = self.n - tr.get("zoom_n", -999)
""", """        if self.zoom_wait is not None or self.report_req is not None or self.zooms_left <= 0:
            return False
        if tr.get("lb_go") is not None and self.n - tr["lb_go"] < 80:
            return self._inside_by(tr["xy"]) >= -FENCE_SLACK_M and float(np.hypot(*tr["xy"])) >= DOCK_EXCLUDE_M
        since = self.n - tr.get("zoom_n", -999)
""")
rep("""                prio = (2 if (RUNNERS and tr.get("runner")) else 1, 1 if (tr.get("zooms", 0) == 0 or tr.get("unsure")) else 0, score)
""", """                prio = (3 if tr.get("lb_go") is not None else 2 if (RUNNERS and tr.get("runner")) else 1,
                        1 if (tr.get("zooms", 0) == 0 or tr.get("unsure")) else 0, score)
""")

# ---- the button: the look-back close-up
rep("""        req, self.zoom_req = self.zoom_req, None
        if req is None or self.zoom_wait is not None or self.held[ZOOM] > 0.5:
            return
""", """        if self.lb is not None and self.lb["stage"] in ("turn", "wait"):
            self.zoom_req = None                         # no other close-up while looking back
            g = self.lb
            if g["stage"] == "wait" or self.zoom_wait is not None or self.held[ZOOM] > 0.5 or abs(self.yaw_rate) > 50.0:
                return
            w, h = self.feed_wh
            pose = self._frame_pose(state)
            z = float(self._ground(g["xy"])[0]) + 0.9
            px = pose.project(np.array([g["xy"][0], g["xy"][1], z]), w, h, COLOUR_VFOV_DEG)
            if px is None or not (0.12 * w <= px[0] <= 0.88 * w and 0.08 * h <= px[1] <= 0.92 * h):
                return
            ray = pose.ray(px[0], px[1], w, h, COLOUR_VFOV_DEG)
            spot = self._hit(pose.eye, ray, lift=0.9)
            if spot is not None:
                target = np.array([spot[0], spot[1], float(self._ground(spot)[0]) + 0.9])
            else:
                target = pose.eye + 50.0 * ray
            eye = (np.array([state[0], state[1], state[HEIGHT]], dtype=np.float64)
                   + np.asarray(state[VELOCITY], dtype=np.float64) * DRAW_LEAD_S)
            fwd = target - eye
            fwd = fwd / max(1e-6, float(np.linalg.norm(fwd)))
            action[ZOOM] = 1.0
            action[ZOOM_LENS] = 1.0
            action[ZOOM_BOX] = (float(px[0] / w), float(px[1] / h), 0.1, 0.1)
            self.zoom_wait = (-1, self.n, (eye, fwd, pose.up))
            g["stage"] = "wait"
            return
        req, self.zoom_req = self.zoom_req, None
        if req is None or self.zoom_wait is not None or self.held[ZOOM] > 0.5:
            return
""")

# ---- flying: stop and turn the nose
rep("""    def _fly(self, state, action):
        xy = state[POSITION]
        if WATCH and not self.homing and self._watch_step(state):
""", """    def _lb_want(self, tr, who, why, state):
        \"\"\"The reported man whose last place is worth a look before this close-up is put down as him (or None).\"\"\"
        if self.lb is not None or self.homing or self.watch is not None or self.lb_count >= LB_TOTAL:
            return None
        if self.zooms_left < LB_MIN_ZOOMS or (RUNNERS and tr.get("runner")) or self.reid.session is None:
            return None
        if isinstance(who, str):
            k = self.last_best if who == "unsure" else None
        elif who is not None and why == "look":
            k = int(who)
        else:
            k = None
        if k is None or k in tr.get("lb_done", ()) or self.last_p is None or self.last_p >= LB_P_MAX:
            return None
        M = self.men[k]
        if M.get("runner") or self.n - M["last_n"] < LB_MIN_DT_S * 10 or self.n - M.get("lb_n", -10 ** 9) < 100:
            return None
        A = np.asarray(M["last_xy"], dtype=float)
        if float(np.hypot(*(A - tr["xy"]))) < LB_MIN_M:
            return None
        here = np.asarray(state[POSITION], dtype=float)
        if not (LB_NEAR_M <= float(np.hypot(*(A - here))) <= LB_FAR_M):
            return None
        home_s = float(np.hypot(*here)) / MAX_HORIZONTAL_MPS + HOME_MARGIN_S
        if state[TIME_LEFT] < home_s + 30.0:
            return None
        if self.day_docked and DAY_PASSES <= 1 and self._day_slack_s(state) < LB_S + 2.0:
            return None
        return k

    def _lb_back(self, image, aim):
        \"\"\"The close-up of his last place: is a man plainly him standing there?\"\"\"
        g = self.lb
        if g is None:
            return
        height, width = image.shape[:2]
        M = self.men[g["k"]]
        d_new = self._d_trusted(g["emb"], M) if M["views"] else 9.0
        found, seen, shown = None, [], None
        for d in self.zoom_net(image):
            if d[0] != 0 or d[1] < LB_SCORE or (d[5] - d[3]) < 24.0:
                continue
            emb = self.reid.embed(image, d[2:])
            if emb is None:
                continue
            dm = self._d_trusted(emb, M)
            xy = self._zoom_place(aim, d, width, height) if aim is not None else None
            off = None if xy is None else float(np.hypot(*(xy - g["xy"])))
            seen.append([round(float(d[1]), 3), round(float(dm), 3), round(float(self._d(emb, g["emb"])), 3),
                         None if off is None else round(off, 1)])
            him = (dm < LB_SAME_D or (dm < LB_REL_D and dm < d_new - LB_REL_MARGIN)
                   or (off is not None and off <= LB_TIGHT_M and dm < LB_TIGHT_D and dm <= d_new))
            if shown is None or dm < shown[0]:
                shown = (dm, d)
            if him and (off is None or off <= LB_RADIUS_M) and (found is None or dm < found[0]):
                found = (dm, xy, emb, d)
        self._lb_close(found, seen, "alibi" if found is not None else "nobody him", width, height, shown, d_new)

    def _lb_close(self, found, seen, res, width=None, height=None, shown=None, d_new=None):
        \"\"\"End the look back: an alibi clears the waiting track of him; without one the first call stands.\"\"\"
        g = self.lb
        k = g["k"]
        M = self.men[k]
        tr = self.tracks[g["idx"]]
        M["lb_n"] = self.n
        if found is not None:
            dm, xy, emb, _d = found
            place = np.array(xy if xy is not None else g["xy"], dtype=float)
            self._seen_at(M, place, self.n)
            M["alibi"] = (self.n, place)
            tr.setdefault("alibi_not", {})[k] = self.n
            tr["lb_go"] = self.n
            g["stage"] = "back"
            g["n1"], g["err"] = self.n, 180.0
        else:
            who = g["who"]
            if tr.get("man") is None:
                if isinstance(who, str):
                    tr["unsure"] = tr.get("unsure", 0) + 1
                elif who is not None:
                    tr["man"] = int(who)
                    self._seen_at(M, np.array(tr["xy"], dtype=float), self.n)
            g["stage"] = "done"
        box = shown[1] if shown is not None else None
        entry = dict(day=True, by=2, lb=1, main=g.get("zi"), k=k, track=g["idx"], res=res,
                     xy=[round(float(q), 1) for q in g["xy"]], sxy=[round(float(q), 1) for q in g["sxy"]],
                     box=None if box is None else [round(float(q), 1) for q in box[2:]],
                     p=0.0 if box is None else round(float(box[1]), 3), seen=seen,
                     d_new=None if d_new is None else round(float(d_new), 3), took=round((self.n - g["n0"]) / 10.0, 1),
                     first=g["who"], zi=len(self.zoom_log))
        self.zoom_log.append(entry)
        self.lb_log.append(entry)

    def _lb_step(self, state):
        \"\"\"Keep or end the look back; True while the drone holds still for it.\"\"\"
        g = self.lb
        if g is None:
            return False
        if g["stage"] in ("turn", "wait") and (self.homing or self.n - g["n0"] > LB_S * 10):
            if self.zoom_wait is not None and self.zoom_wait[0] == -1:
                self.zoom_wait = None
            self._lb_close(None, None, "timed out")
        if g["stage"] == "back" and (self.n - g["n1"] > 25 or g.get("err", 180.0) < 12.0
                                     or self.tracks[g["idx"]].get("lb_go") is None):
            g["stage"] = "done"
        if g["stage"] == "done":
            self.lb = None
            return False
        return True

    def _lb_fly(self, state, action):
        \"\"\"Hold still, nose on his last place (then back on the man who waits).\"\"\"
        g = self.lb
        xy = np.asarray(state[POSITION], dtype=np.float64)
        aim = (g["sxy"] if g["stage"] == "back" else g["xy"]) - xy
        h = math.radians(state[HEADING])
        err = (math.atan2(aim[0], aim[1]) - h + math.pi) % (2 * math.pi) - math.pi
        g["err"] = abs(math.degrees(err))
        action[3] = np.clip(TURN_GAIN * math.degrees(err) / 90.0, -1.0, 1.0)
        action[0] = action[1] = 0.0
        if g["stage"] != "back":
            # the place in the middle of the frame, top to bottom (the sweep's tilt shows only 5-54 m ahead)
            gz = float(self._ground(g["xy"])[0])
            tilt = -math.degrees(math.atan2(float(state[HEIGHT]) - (gz + 1.0), max(float(np.hypot(*aim)), 1.0)))
            action[GIMBAL] = float(np.clip(tilt, -70.0, -10.0)) / 90.0
        self._hold_height(state, action, xy)

    def _fly(self, state, action):
        xy = state[POSITION]
        if LOOKBACK and self.lb is not None and self._lb_step(state):
            self._lb_fly(state, action)
            self.detoured = True
            return
        if WATCH and not self.homing and self._watch_step(state):
""")
open(dst, "w").write(s)
print("written", dst)
