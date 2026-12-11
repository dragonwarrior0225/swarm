"""night_src17 -> night_src20: after the loop, search the cells no frame has held closely (off by default).

  python3 n200/mk20.py n200/night_src17.py n200/night_src20.py

SP_N_MOP=1  the night patrol keeps the simulator's own book of searched cells (2 m cells inside the fence; a cell is
            searched once a thermal frame taken from 20 m or lower holds its centre with one pixel spanning no more
            than 1/12 m of ground there), a little stricter than the rule. When the loop is done and time is left,
            it flies to the patches still unsearched, nearest and biggest first, looks at each, and goes home with
            the usual time in hand plus SP_N_MOP_SPARE seconds. The stand-off patrol leaves 0.6-2 % of the cells
            unsearched (east and south-east edge near the dock, the far south-west lobe): c40/cov223.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_MOP = _flag("SP_N_MOP", "0")                                # after the loop: search the cells no frame has held closely
N_MOP_VIEW_M = float(os.environ.get("SP_N_MOP_VIEW", 22.0))     # look at a patch from this far over the ground
N_MOP_MIN = int(os.environ.get("SP_N_MOP_MIN", 4))              # a patch worth a visit has at least this many cells
N_MOP_PATCH_M = float(os.environ.get("SP_N_MOP_PATCH", 9.0))    # cells this near each other make one patch
N_MOP_SPARE_S = float(os.environ.get("SP_N_MOP_SPARE", 6.0))    # seconds kept in hand over the time home
N_MOP_LOOK_S = float(os.environ.get("SP_N_MOP_LOOK", 7.0))      # at most this long on one patch once there
N_MOP_PIXEL_M = float(os.environ.get("SP_N_MOP_PIXEL", 0.079))  # the rule says 0.0833 m of ground per pixel
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''        self.eye = np.zeros(3)

    def start(self):''',
    '''        self.eye = np.zeros(3)
        self.cells = None             # the park's cells, east, north, height over the dock ...
        self.cell_up = None           # ... the ground's upward normal at each ...
        self.cov = None               # ... and whether a frame has held it closely
        self.mop = None               # the patch being looked at after the loop

    def start(self):''')

# the loop's end: to the patches left, when the loop was flown to its end
rep('''            if self.idx >= last - 1 or left < self._home_s(xy):
                self.stage = "home"
            else:''',
    '''            if self.idx >= last - 1 or left < self._home_s(xy):
                self.stage = "mop" if (N_MOP and self.idx >= last - 1 and self.cov is not None) else "home"
                if self.stage == "mop":
                    self.log.append(dict(t=round(self.tf, 1), what="mop start", left=int((~self.cov).sum()), cells=int(len(self.cov))))
            else:''')

rep('''        # home: press return once the straight line to the dock stays inside the fence, else follow the loop round the
        # shorter way to its point nearest the dock''',
    '''        if self.stage == "mop":
            if self._mop(state, action, xy, h, left):
                return
            self.stage = "home"
            self.log.append(dict(t=round(self.tf, 1), what="mop end", left=int((~self.cov).sum())))
        # home: press return once the straight line to the dock stays inside the fence, else follow the loop round the
        # shorter way to its point nearest the dock''')

rep('''    def _slack_s(self, xy, left):''',
    '''    def _lay_cells(self):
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
            need = go / 4.2 + 4.0
            if left - need < self._home_s(at) + N_MOP_SPARE_S:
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
        if left < self._home_s(xy) + N_MOP_SPARE_S:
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

    def _slack_s(self, xy, left):''')

rep('''        hag = float(pose.eye[2]) - float(L._ground(pose.eye[:2])[0])
        seen = []''',
    '''        hag = float(pose.eye[2]) - float(L._ground(pose.eye[:2])[0])
        if N_MOP:
            self._mark(pose, hag)
        seen = []''')

open(dst, "w").write(s)
print("wrote", dst, len(s))
