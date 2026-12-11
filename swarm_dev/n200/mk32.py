"""v233-style baked agent -> + a score map for the night net's person boxes (SP_N_SMAP, on by default).

  python3 n200/mk32.py SRC_AGENT_PY DST_AGENT_PY "s_in:s_out,s_in:s_out,..."

Why (2026-12-09): the night net fine-tuned on close pairs of crew men (models/therm_crowd_b) finds both men of a close
pair far more often and more men at every size, but at the same score it also gives about twice the false person boxes
(flight logs of v244: 21.6 vs 10.2 per 100 frames at 0.3). Every rule of the night patrol (new tracks at N_CAND, hits at
0.5, sure at N_SURE_P, reports) was tuned on the old net's scores, so the extra false boxes became extra 'look' trips
(4.9 -> 7.7 per night) and lost coverage. The map sends each new-net score to the old net's score that has the same
false-box rate, so every threshold keeps its false-box meaning and only the gain in found men remains.
Piecewise linear between the given points; identity outside them. Dog-class scores are left as they are.
"""
import sys
src, dst, table = sys.argv[1], sys.argv[2], sys.argv[3]
pts = [tuple(float(v) for v in p.split(":")) for p in table.split(",")]
assert all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(pts, pts[1:])), "map must increase"
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


rep('''class Detector:
    def __init__(self, name):
        self.session = None
''', f'''N_SMAP = _flag("SP_N_SMAP", "1")                                 # night net person scores mapped to the old net's scale
N_SMAP_PTS = {tuple(pts)!r}


def _smap(v, pts=N_SMAP_PTS):
    if v <= pts[0][0] or v >= pts[-1][0]:
        return v
    for (a, fa), (b, fb) in zip(pts, pts[1:]):
        if v <= b:
            return fa + (fb - fa) * (v - a) / (b - a)
    return v


class Detector:
    def __init__(self, name, smap=False):
        self.smap = smap
        self.session = None
''')
rep('''        out = self.session.run(None, {"x": x})[0][0]
        return decode(out)
''', '''        out = self.session.run(None, {"x": x})[0][0]
        if self.smap:
            return [(c, _smap(float(sc)) if c == 0 else sc, x0, y0, x1, y1) for c, sc, x0, y0, x1, y1 in decode(out)]
        return decode(out)
''')
rep('''        self.net = Detector("model_night200.onnx")''', '''        self.net = Detector("model_night200.onnx", smap=N_SMAP)''')
open(dst, "w").write(s)
print("ok", dst, pts)
