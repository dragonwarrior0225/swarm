"""night_src29 -> night_src30: the sideways look can actually move.

  python3 n200/mk30.py SRC DST        (SRC: night_src29.py or a built/baked agent with the same _crew_side text)

Logging flights of v235 (src28, scratchpad smoke235d, 4 crew seeds) showed every request rejected:
  - 'ear': the drone flies the straight chord to the new station, which passes the crew's middle at r cos(a/2), i.e.
    r (1 - cos(a/2)) nearer than now (2.3 m at 50 m, 1.4 m at 30 m for 35 deg), always more than the 1 m allowed.
    A thief reacts once, when the drone first comes within his own hearing distance (theft.py), so only a real approach
    matters: the allowance is now 1 m plus that chord sag.
  - 'fence': one side outside the fence or the sight line crosses it. Now a second try at 0.6 x N_CS_DEG on each side when
    neither full-angle side is usable.
Everything else (trigger, at most N_CS_MAX moves, N_CS_GAP_S apart) is unchanged.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''        best = None
        for sgn in (1.0, -1.0):
            a = math.radians(N_CS_DEG) * sgn
            ca, sa = math.cos(a), math.sin(a)
            to = mid + np.array([ca * off[0] - sa * off[1], sa * off[0] + ca * off[1]])
            if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                continue
            if N_CREW_NEAR_EAR:
                seg = to - xy
                L2 = max(1e-9, float(seg @ seg))
                u = np.clip(((P - xy) @ seg) / L2, 0.0, 1.0)
                near = float(np.min(np.hypot(*(P - (xy + u[:, None] * seg)).T)))
                now = float(np.min(np.hypot(*(P - xy).T)))
                if near < min(self._safe_ground_m() + 1.0, now - 1.0):
                    continue
            los = (mid - to) / max(1e-6, float(np.hypot(*(mid - to))))
            across = 1.0 - abs(float(los @ axis)) if axis is not None else 0.5
            if best is None or across > best[0]:
                best = (across, to)
        if best is None:
            return
''', '''        best = None
        for frac in (1.0, 0.6):
            for sgn in (1.0, -1.0):
                a = math.radians(N_CS_DEG * frac) * sgn
                ca, sa = math.cos(a), math.sin(a)
                to = mid + np.array([ca * off[0] - sa * off[1], sa * off[0] + ca * off[1]])
                if not (bool(_inside(self.fence, to[None])[0]) and _line_clear(self.fence, xy, to)):
                    continue
                if N_CREW_NEAR_EAR:
                    seg = to - xy
                    L2 = max(1e-9, float(seg @ seg))
                    u = np.clip(((P - xy) @ seg) / L2, 0.0, 1.0)
                    near = float(np.min(np.hypot(*(P - (xy + u[:, None] * seg)).T)))
                    now = float(np.min(np.hypot(*(P - xy).T)))
                    sag = r * (1.0 - math.cos(0.5 * abs(a)))
                    if near < min(self._safe_ground_m() + 1.0, now - 1.0 - sag):
                        continue
                los = (mid - to) / max(1e-6, float(np.hypot(*(mid - to))))
                across = 1.0 - abs(float(los @ axis)) if axis is not None else 0.5
                if best is None or across > best[0]:
                    best = (across, to)
            if best is not None:
                break
        if best is None:
            return
''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
