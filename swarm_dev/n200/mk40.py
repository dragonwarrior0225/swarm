"""v261 = v260 + by day a FOLLOW-UP LOOK at a figure the wide picture has lost.
A close-up is only ever asked for a figure the wide finder boxes in the current frame. A man stooping at a table, frozen
or hiding is often not boxed again, so a first close-up that left him open (a person scored 0.35-0.6, a report held by
the box gate, a half-hidden veto, an "unsure" who-is-who call, an alibi after a look back) was never followed by a
second one, though the drone passed him at 1-20 m. Now such a track is close-up'd again at its last place, without
waiting for the wide finder: a few seconds later, preferably from nearer, while the place is in the wide picture.
2026-12-10, 409 dev flights of v260: of 38 day mistakes 13 were of this kind (never sure 5, box gate 3, half hidden 2,
unsure 2, put off 1).      python3 n200/mk40.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


# ---- constants
rep("""LB_MIN_ZOOMS = 12
""", """LB_MIN_ZOOMS = 12
FOLLOWUP = _flag("SP_FOLLOWUP", "1")                             # by day: a second close-up of an open figure the wide picture lost
FU_P = float(os.environ.get("SP_FU_P", 0.35))                    # open = a person scored at least this, not settled
FU_WAIT, FU_SLOW = int(os.environ.get("SP_FU_WAIT", 25)), int(os.environ.get("SP_FU_SLOW", 50))   # decisions after the last look: from nearer / from anywhere
FU_CLOSER = float(os.environ.get("SP_FU_CLOSER", 0.85))          # "nearer" = this share of the last look's range
FU_RANGE_M = float(os.environ.get("SP_FU_RANGE", 40.0))          # never from further than this
FU_MAX, FU_TOTAL = int(os.environ.get("SP_FU_MAX", 3)), int(os.environ.get("SP_FU_TOTAL", 12))    # per figure, per patrol
FU_LIFE_S = float(os.environ.get("SP_FU_LIFE", 45.0))            # a figure is followed up this long after its first open look
FU_MIN_LEFT = 15                                                 # close-ups kept for the rest of the patrol
FU_INSIDE_M = 0.5
FU_LB_WAIT = 5
""")

# ---- state
rep("""        self.lb_log = []
""", """        self.lb_log = []
        self.fu_total = 0
""")

# ---- the request: after the frame's own figures have asked
rep("""        if COVIS and not (WATCH_NO_COVIS and (self.watch is not None or float(state[TILT]) > -30.0)):
""", """        if (FOLLOWUP and self.day and colour and self.fence is not None and MIN_REPORT_HAG_M <= hag <= MAX_REPORT_HAG_M
                and (self.zoom_req is None or self.zoom_req[1] < (1, 1, 0.0)) and self.zoom_wait is None
                and self.report_req is None and not self.report_queue and self.held[ZOOM] <= 0.5
                and self.lb is None and self.watch is None and not self.homing
                and self.zooms_left > FU_MIN_LEFT and self.reports < MAX_REPORTS and self.fu_total < FU_TOTAL):
            pick = None
            for i, tr in enumerate(self.tracks):
                if tr.get("man") is not None or tr.get("dead") or (RUNNERS and tr.get("runner")) or not tr.get("seen"):
                    continue
                lbgo = tr.get("lb_go") is not None and t_now - tr["lb_go"] < 80
                if tr.get("fu_n") is None and not lbgo:
                    continue
                since = t_now - tr.get("zoom_n", -999)
                if since < (FU_LB_WAIT if lbgo else FU_WAIT) or tr.get("fu_count", 0) >= FU_MAX:
                    continue
                if not lbgo and t_now - tr.get("fu_first", t_now) > FU_LIFE_S * 10:
                    continue
                p2 = np.asarray(tr["xy"], dtype=float)
                rng = float(np.hypot(*(p2 - pose.eye[:2])))
                if rng > FU_RANGE_M or self._inside_by(p2) < FU_INSIDE_M or float(np.hypot(*p2)) < DOCK_EXCLUDE_M:
                    continue
                last = tr.get("fu_rng")
                if not lbgo and since < FU_SLOW and last is not None and rng > FU_CLOSER * last:
                    continue
                px = pose.project(np.array([p2[0], p2[1], float(self._ground(p2)[0]) + 0.9]), width, height, vfov)
                if px is None or not (0.08 * width <= px[0] <= 0.92 * width and 0.08 * height <= px[1] <= 0.92 * height):
                    continue
                key = (1 if lbgo else 0, -rng)
                if pick is None or key > pick[0]:
                    pick = (key, i, px)
            if pick is not None:
                _key, i, px = pick
                tr = self.tracks[i]
                tr["frame"] = dict(pose=pose, width=width, height=height, vfov=vfov,
                                   box=(px[0] - 8.0, px[1] - 16.0, px[0] + 8.0, px[1] + 16.0))
                tr["seen"] = (tr["seen"][0], px[0] / width, px[1] / height)
                tr["fu_count"] = tr.get("fu_count", 0) + 1
                tr["fu_go"] = t_now
                self.fu_total += 1
                self.zoom_req = (i, (1, 1, 0.0))
        if COVIS and not (WATCH_NO_COVIS and (self.watch is not None or float(state[TILT]) > -30.0)):
""")

# ---- after every day close-up: is the figure still open?
rep("""        info["zi"] = len(self.zoom_log)
        self.zoom_log.append(info)
        if self.by_now:
""", """        if FOLLOWUP and self.day:
            if tr.pop("fu_go", None) is not None:
                info["fu"] = tr.get("fu_count", 0)
            if (tr.get("man") is None and not tr.get("dead") and person is not None and best is not None and best[0] == 0
                    and p >= FU_P and dog < DOG_VETO and not (RUNNERS and tr.get("runner"))
                    and not info.get("deferred") and not info.get("report") and not info.get("pending")
                    and self.fence is not None and self._inside_by(tr["xy"]) >= FU_INSIDE_M
                    and float(np.hypot(*tr["xy"])) >= DOCK_EXCLUDE_M):
                tr["fu_n"] = self.n
                tr.setdefault("fu_first", self.n)
                tr["fu_rng"] = None if aim is None else float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - np.asarray(aim[0][:2]))))
                info["open"] = True
            else:
                tr.pop("fu_n", None)
        info["zi"] = len(self.zoom_log)
        self.zoom_log.append(info)
        if self.by_now:
""")

s = s.replace('"""Swarm Sentinel agent v260 (', '"""Swarm Sentinel agent v261 (v260 + by day a follow-up close-up of an open figure the wide picture lost) -- v260 (', 1)
open(dst, "w").write(s)
