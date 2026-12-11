"""v251 = v250 + by day: a report is put off for another close-up when neither the close-up net (score under QG_P) nor the
box refiner (rating under QG_Q) is sure of the box (2026-12-09: on 1541 logged day reports that held 13 of the 14 boxes
the judge found off the man, and 17 % of all reports).   python3 n200/mk35.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


rep("DOCK_DAY_M = 0.3 ", """QGATE = _flag("SP_QGATE", "1")                                    # by day: no report from a close-up whose box nobody is sure of ...
QG_P = float(os.environ.get("SP_QG_P", 0.8))                     # ... the close-up net scoring the man under this
QG_Q = float(os.environ.get("SP_QG_Q", 0.82))                    # ... and the refiner rating its box under this
QG_LOOKS = int(os.environ.get("SP_QG_LOOKS", 2))                 # ... for this many more close-ups of him
QG_WAIT = int(os.environ.get("SP_QG_WAIT", 20))                  # ... each this many decisions after the last
DOCK_DAY_M = 0.3 """)
rep("""        if tr.get("unsure") and since >= UNSURE_WAIT_DECISIONS and tr.get("zooms", 0) < cap + 1 + tr.get("partial", 0):
""", """        if (tr.get("unsure") and since >= (QG_WAIT if tr.get("qwait_now") else UNSURE_WAIT_DECISIONS)
                and tr.get("zooms", 0) < cap + 1 + tr.get("partial", 0) + tr.get("qwait", 0)):
""")
rep("""            else:
                _c, _s, l, t, r, b = person
                if self.refiner is not None and self.refiner.session is not None:
                    rf = self.refiner.refine(image, (l, t, r, b))
                    if rf is not None:
                        nb, q = rf
                        info["ref"] = [[round(float(v), 1) for v in nb], round(q, 3)]
                        if q < REF_Q:
                            l, t = max(0.0, nb[0]), max(0.0, nb[1])
                            r, b = min(float(width), nb[2]), min(float(height), nb[3])
                            info["refined"] = True
""", """            elif self._qwait(image, person, tr, info, runner, p):
                pass
            else:
                _c, _s, l, t, r, b = person
                rf = self.rf_now
                if rf is None and self.refiner is not None and self.refiner.session is not None:
                    rf = self.refiner.refine(image, (l, t, r, b))
                if rf is not None:
                    nb, q = rf
                    info["ref"] = [[round(float(v), 1) for v in nb], round(q, 3)]
                    if q < REF_Q:
                        l, t = max(0.0, nb[0]), max(0.0, nb[1])
                        r, b = min(float(width), nb[2]), min(float(height), nb[3])
                        info["refined"] = True
""")
rep("""    def _partial(self, person, aim, tr, p):
""", """    def _qwait(self, image, person, tr, info, runner, p):
        \"\"\"By day: whether this report waits for another close-up, the box being one nobody is sure of.\"\"\"
        self.rf_now = None
        tr["qwait_now"] = False
        if not (QGATE and self.day and not runner and self.refiner is not None and self.refiner.session is not None):
            return False
        self.rf_now = self.refiner.refine(image, tuple(person[2:]))
        if self.rf_now is None or p >= QG_P or self.rf_now[1] >= QG_Q:
            return False
        if tr.get("qwait", 0) >= QG_LOOKS or self.homing or self.zooms_left <= 10 or self._watched(tr):
            return False
        tr["qwait"] = tr.get("qwait", 0) + 1
        tr["qwait_now"] = True
        tr["unsure"] = max(tr.get("unsure", 0), 1)
        info["qwait"] = [round(float(p), 3), round(float(self.rf_now[1]), 3)]
        return True

    def _partial(self, person, aim, tr, p):
""")
import re
m = re.search(r"class LegacyController:.*?    def reset\(self\):\n", s, re.S)
s = s[:m.end()] + "        self.rf_now = None\n" + s[m.end():]
rep('"""Swarm Sentinel agent v250 (', '"""Swarm Sentinel agent v251 (v250 + by day a report waits for a surer close-up when score < 0.8 and box rating < 0.82) -- v250 (')
open(dst, "w").write(s)
print("ok")
