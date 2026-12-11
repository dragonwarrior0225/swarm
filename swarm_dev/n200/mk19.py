"""night_src18 -> night_src19: two more options for a man followed in from outside the fence (off by default).

  python3 n200/mk19.py n200/night_src18.py n200/night_src19.py

SP_N_NOWAIT=3          a man with the proof "entry" never waits for his group (2: only beside followed reported men).
SP_N_MIN_PX_ENTRY=16   his box may be this small on the reported frame (default: SP_N_MIN_PX, 20).
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_MIN_PX_ENTRY = float(os.environ.get("SP_N_MIN_PX_ENTRY", 0.0))  # > 0: box height allowed for a man followed in from outside
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''            elif y1 - y0 < N_MIN_PX:
                why = "small"''',
    '''            elif y1 - y0 < (N_MIN_PX_ENTRY if (N_MIN_PX_ENTRY > 0.0 and tr["entry"] and tr["out_n"] >= 2) else N_MIN_PX):
                why = "small"''')

rep('''                if N_NOWAIT and mixed and not hidden and self._beside(o, grp):''',
    '''                if N_NOWAIT >= 3 and (o.get("proof") or "").startswith("entry"):
                    queue = [o]                              # followed in from outside: he is new whoever stands with him
                    o["proof"] = (o.get("proof") or "") + "+alone"
                    break
                if N_NOWAIT and mixed and not hidden and self._beside(o, grp):''')
open(dst, "w").write(s)
print("written", dst, len(s))
