"""night_src25 -> night_src26: the sideways look keeps out of earshot (fix before its first flight).

  python3 n200/mk26.py n200/night_src25.py n200/night_src26.py

The side move flies a straight chord between two points at the same range round the crew's middle; the chord passes
up to 5 % nearer the men. With SP_N_CREW_NEAR_EAR (default) a side point is taken only if the chord stays beyond the
hearing distance (+1 m) from every point of the crew.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''            if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                continue
            los = (mid - to) / max(1e-6, float(np.hypot(*(mid - to))))''',
    '''            if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                continue
            if N_CREW_NEAR_EAR:
                seg = to - xy
                L2 = max(1e-9, float(seg @ seg))
                u = np.clip(((P - xy) @ seg) / L2, 0.0, 1.0)
                near = float(np.min(np.hypot(*(P - (xy + u[:, None] * seg)).T)))
                if near < self._safe_ground_m() + 1.0:
                    continue
            los = (mid - to) / max(1e-6, float(np.hypot(*(mid - to))))''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
