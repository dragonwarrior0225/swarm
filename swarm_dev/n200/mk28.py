"""night_src27 -> night_src28: the sideways look fires where it is needed.

  python3 n200/mk28.py n200/night_src27.py n200/night_src28.py

Smoke and dev logs 2026-12-08: a crew figure stuck >= 8 s arises on 21 of 66 crew nights, with the drone 27-61 m from it
(median 41 m), i.e. already within earshot, so the earshot guard of src26 (chord beyond the hearing distance) blocked
every move. Guard now: the chord comes no nearer any crew point than the drone is now (-1 m), and if the drone is beyond
the hearing distance it stays beyond. A merged box ('big': taller or wider than one man) now counts as stuck too.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''                near = float(np.min(np.hypot(*(P - (xy + u[:, None] * seg)).T)))
                if near < self._safe_ground_m() + 1.0:
                    continue''',
    '''                near = float(np.min(np.hypot(*(P - (xy + u[:, None] * seg)).T)))
                now = float(np.min(np.hypot(*(P - xy).T)))
                if near < min(self._safe_ground_m() + 1.0, now - 1.0):
                    continue''')
rep('''                if why in ("mixed", "crowded", "held", "wait"):''',
    '''                if why in ("mixed", "crowded", "held", "wait", "big"):''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
