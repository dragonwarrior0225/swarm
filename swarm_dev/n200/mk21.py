"""night_src20 -> night_src21: the mop-up's own, measured time home (still off by default).

  python3 n200/mk21.py n200/night_src20.py n200/night_src21.py

v227 (src20) almost never mopped: the loop's time-home estimate (33-36 s beside the dock) left no room, while the 882
logged flights came home in 11 + 0.32 s per metre from the dock, at most 7 s over that (18-24 s from within 30 m).
SP_N_MOP_HOME0 / SP_N_MOP_HOME1: where the straight line to the dock is clear (return is pressed at once), the mop-up
counts SP_N_MOP_HOME0 + SP_N_MOP_HOME1 x metres as the time home (25 + 0.34 d: 7 s over the worst logged flight);
elsewhere the loop's estimate plus SP_N_MOP_SPARE as before. Viewing points are kept within SP_N_MOP_REACH m of the dock.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_MOP_PIXEL_M = float(os.environ.get("SP_N_MOP_PIXEL", 0.079))  # the rule says 0.0833 m of ground per pixel''',
    '''N_MOP_PIXEL_M = float(os.environ.get("SP_N_MOP_PIXEL", 0.079))  # the rule says 0.0833 m of ground per pixel
N_MOP_HOME0 = float(os.environ.get("SP_N_MOP_HOME0", 25.0))     # time home from a place with a clear line to the dock: this ...
N_MOP_HOME1 = float(os.environ.get("SP_N_MOP_HOME1", 0.34))     # ... plus this per metre (logged: 11 + 0.32 d, at most 7 s more)
N_MOP_REACH_M = float(os.environ.get("SP_N_MOP_REACH", 48.0))   # look from no further from the dock than this''')

rep('''    def _mop_pick(self, xy, left):''',
    '''    def _mop_home_s(self, xy):
        """Seconds to keep for the way home from a place during the mop-up."""
        if float(np.hypot(*xy)) <= N_MOP_REACH_M + 6.0 and _line_clear(self.fence, xy, (0.0, 0.0)):
            return N_MOP_HOME0 + N_MOP_HOME1 * float(np.hypot(*xy))
        return self._home_s(xy) + N_MOP_SPARE_S

    def _mop_pick(self, xy, left):''')

rep('''            if go > 1.0 and not (_line_clear(self.fence, xy, at) and bool(_inside(self.fence, at[None])[0])):
                continue
            need = go / 4.2 + 4.0
            if left - need < self._home_s(at) + N_MOP_SPARE_S:
                continue''',
    '''            if go > 1.0 and not (_line_clear(self.fence, xy, at) and bool(_inside(self.fence, at[None])[0])):
                continue
            if float(np.hypot(*at)) > N_MOP_REACH_M:
                continue
            need = go / 4.2 + 4.0
            if left - need < self._mop_home_s(at):
                continue''')

rep('''        if left < self._home_s(xy) + N_MOP_SPARE_S:
            self.mop = None
            return False''',
    '''        if left < self._mop_home_s(xy):
            self.mop = None
            return False''')

open(dst, "w").write(s)
print("wrote", dst, len(s))
