"""v263 = v261 + the ACTIVE follow-up look: when an open figure's last place is not in the wide picture (the drone has
come too near, passed it, or turned away), the drone stops, turns its nose and camera on the place (the look-back's
own manoeuvre) and takes the close-up there; the picture is read as an ordinary close-up of that figure.
v261's passive version only fires when the place happens to lie in the sweep's frame (5-54 m ahead): on the 18 smoke
flights it reached a real man 6 times in 13, and never the men it was built for.
Only for figures with a person score >= 0.45 on file, from 12-35 m, 3 s after the last look once the drone is moving
away (or 6 s), at most 2 a figure and 3 a patrol, 3.5 s each.      python3 n200/mk41.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


rep("""FU_LB_WAIT = 5
""", """FU_LB_WAIT = 5
FU_ACTIVE = _flag("SP_FU_ACTIVE", "1")                           # ... turning to the place when it is out of the picture
FU_ACT_P = float(os.environ.get("SP_FU_ACT_P", 0.45))            # only for a figure with a person score this high on file
FU_ACT_MIN_M, FU_ACT_MAX_M = float(os.environ.get("SP_FU_ACT_MIN", 12.0)), float(os.environ.get("SP_FU_ACT_FAR", 35.0))
FU_ACT_WAIT, FU_ACT_SLOW = int(os.environ.get("SP_FU_ACT_WAIT", 30)), int(os.environ.get("SP_FU_ACT_SLOW", 60))
FU_ACT_EACH, FU_ACT_TOTAL = int(os.environ.get("SP_FU_ACT_EACH", 2)), int(os.environ.get("SP_FU_ACT_TOTAL", 3))
FU_S = float(os.environ.get("SP_FU_S", 3.5))
""")
rep("""        self.fu_total = 0
""", """        self.fu_total = 0
        self.fu_act = 0
""")

# ---- the request
rep("""                last = tr.get("fu_rng")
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
""", """                last = tr.get("fu_rng")
                before, tr["fu_r"] = tr.get("fu_r"), (t_now, rng)
                away = before is not None and t_now - before[0] <= 5 and rng > before[1] + 0.05
                px = pose.project(np.array([p2[0], p2[1], float(self._ground(p2)[0]) + 0.9]), width, height, vfov)
                shown = px is not None and 0.08 * width <= px[0] <= 0.92 * width and 0.08 * height <= px[1] <= 0.92 * height
                if shown:
                    if not lbgo and since < FU_SLOW and last is not None and rng > FU_CLOSER * last:
                        continue
                else:
                    if not (FU_ACTIVE and self.fu_act < FU_ACT_TOTAL and tr.get("fu_act", 0) < FU_ACT_EACH
                            and (lbgo or tr.get("best_person", 0.0) >= FU_ACT_P)
                            and FU_ACT_MIN_M <= rng <= FU_ACT_MAX_M and self.linger is None
                            and since >= FU_ACT_WAIT and (away or since >= FU_ACT_SLOW or lbgo)):
                        continue
                    px = None
                key = (1 if lbgo else 0, 1 if shown else 0, -rng)
                if pick is None or key > pick[0]:
                    pick = (key, i, px)
            if pick is not None:
                _key, i, px = pick
                tr = self.tracks[i]
                tr["fu_count"] = tr.get("fu_count", 0) + 1
                self.fu_total += 1
                if px is None:
                    tr["fu_act"] = tr.get("fu_act", 0) + 1
                    self.fu_act += 1
                    self.lb = dict(fu=True, idx=i, k=None, n0=t_now, xy=np.array(tr["xy"], dtype=float), stage="turn")
                    self.zoom_req = None
                else:
                    tr["frame"] = dict(pose=pose, width=width, height=height, vfov=vfov,
                                       box=(px[0] - 8.0, px[1] - 16.0, px[0] + 8.0, px[1] + 16.0))
                    tr["seen"] = (tr["seen"][0], px[0] / width, px[1] / height)
                    tr["fu_go"] = "p"
                    self.zoom_req = (i, (1, 1, 0.0))
""")

# ---- the close-up of the place, asked while the drone holds still with its nose on it
rep("""            self.zoom_wait = (-1, self.n, (eye, fwd, pose.up))
            g["stage"] = "wait"
            return
""", """            if g.get("fu"):
                tr = self.tracks[g["idx"]]
                tr["zooms"] = tr.get("zooms", 0) + 1
                tr["fu_go"] = "a"
                self.zoom_wait = (g["idx"], self.n, (eye, fwd, pose.up))
            else:
                self.zoom_wait = (-1, self.n, (eye, fwd, pose.up))
            g["stage"] = "wait"
            return
""")
rep("""                if idx == -1 and self.lb is not None:
                    self._lb_close(None, None, "no picture")
            return
        self.zoom_wait = None
""", """                if idx == -1 and self.lb is not None:
                    self._lb_close(None, None, "no picture")
                elif self.lb is not None and self.lb.get("fu"):
                    self.lb = None
            return
        self.zoom_wait = None
        if idx != -1 and self.lb is not None and self.lb.get("fu"):
            self.lb = None                               # the follow-up's picture is here: fly on
""")
rep("""        g = self.lb
        if g is None:
            return False
        if g["stage"] in ("turn", "wait") and (self.homing or self.n - g["n0"] > LB_S * 10):
""", """        g = self.lb
        if g is None:
            return False
        if g.get("fu"):
            if self.homing or self.n - g["n0"] > FU_S * 10:
                self.lb = None
                return False
            return True
        if g["stage"] in ("turn", "wait") and (self.homing or self.n - g["n0"] > LB_S * 10):
""")
rep("""            if tr.pop("fu_go", None) is not None:
                info["fu"] = tr.get("fu_count", 0)
""", """            kind = tr.pop("fu_go", None)
            if kind is not None:
                info["fu"] = [tr.get("fu_count", 0), kind]
""")
s = s.replace('"""Swarm Sentinel agent v261 (v260 + by day a follow-up close-up of an open figure the wide picture lost)',
              '"""Swarm Sentinel agent v263 (v260 + by day a follow-up close-up of an open figure the wide picture lost, turning to its place when need be)', 1)
open(dst, "w").write(s)
