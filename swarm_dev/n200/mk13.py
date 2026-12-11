"""Watching from higher and from uphill (v216).  The stand-off geometry probe (dbg/an1207/station_probe.py) showed that a man
between the panel rows is reportable on 70-78 % of thermal frames that look down on him by 18-26 degrees, and on 29-49 %
of frames that look down by 6-18 degrees: the park rises 39 m, and a watching point downhill of the men sees them
behind the tables.  Two switches:
  SP_N_WATCH_M   height over the ground while standing off (the turn over the dock and the watching point); 18 = as before.
                 Reports are valid from up to 24 m and the flight term is full up to 22 m.
  SP_N_DEP_GAIN  what a degree of looking down on the way in is worth when the watching point is chosen (0 = as before).
  python3 n200/mk13.py SRC DST"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()

def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:70])
    s = s.replace(old, new)

sub('''N_GATE_FRAMES = 6
''', '''N_GATE_FRAMES = 6
N_WATCH_M = float(os.environ.get("SP_N_WATCH_M", 18.0))         # over the ground while standing off (dock turn, watching point)
N_DEP_GAIN = float(os.environ.get("SP_N_DEP_GAIN", 0.0))        # a watching point's worth per degree it looks down on the way in
N_DEP_CAP = 24.0
''')
sub('''        rise = below + N_HEIGHT_M - float(state[HEIGHT])''',
    '''        want = N_WATCH_M if (self.stage == "lighthouse" and self.gate is not None) else N_HEIGHT_M
        rise = below + want - float(state[HEIGHT])''')
sub('''            u = min(ang, N_SIDE_DEG) - N_SIDE_COST * cost - 1.0 * max(0.0, g - 64.0)
''', '''            u = min(ang, N_SIDE_DEG) - N_SIDE_COST * cost - 1.0 * max(0.0, g - 64.0)
            if N_DEP_GAIN > 0.0:
                u += N_DEP_GAIN * min(N_DEP_CAP, self._look_down(p, H, g))
''')
sub('''    def _unsettled_ahead(self, xy):''', '''    def _look_down(self, p, H, g):
        """Degrees a camera at the watching height over p looks down on a man standing at H, g metres away over the ground."""
        return math.degrees(math.atan2(float(self.L._ground(np.asarray(p, dtype=np.float64))[0]) + N_WATCH_M
                                       - float(self.L._ground(np.asarray(H, dtype=np.float64))[0]) - 0.9, max(1.0, g)))

    def _unsettled_ahead(self, xy):''')
sub('''                self.log.append(dict(t=round(self.tf, 1), what="stay", gap=round(here, 1), angle=round(best[4])))''',
    '''                self.log.append(dict(t=round(self.tf, 1), what="stay", gap=round(here, 1), angle=round(best[4]),
                                     down=round(self._look_down(xy, H, here), 1)))''')
sub('''                             go=round(best[5], 1), straight=best[2] is None, gap=round(float(gap[best[1]]), 1),
                             angle=round(best[4]), way=best[3]))''',
    '''                             go=round(best[5], 1), straight=best[2] is None, gap=round(float(gap[best[1]]), 1),
                             angle=round(best[4]), way=best[3], down=round(self._look_down(self.anchor, H, float(gap[best[1]])), 1)))''')
open(dst, "w").write(s)
print("wrote", dst)
