"""night_src17 -> night_src18: limits on the "again" rule (a lost reported man taken up again where he stood). Off by default.

  python3 n200/mk18.py n200/night_src17.py n200/night_src18.py

SP_N_AGAIN=0          the rule is off: a figure standing where a reported man was lost stays a free track (held back while
                      that man can be him, but able to earn a proof of its own).
SP_N_AGAIN_BORN=3.0   the rule does not take a track first seen within this many metres inside the fence (or outside it):
                      a figure that came up at the fence line is more likely the next man through the hole than the
                      reported man who stood there a few seconds ago.
SP_N_AGAIN_AGE=20     nor a track younger than ... (0: off) - not used unless set.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_AGAIN = _flag("SP_N_AGAIN", "1")                             # a lost reported man is taken up again where he stood
N_AGAIN_BORN = float(os.environ.get("SP_N_AGAIN_BORN", -99.0))  # ... but not a track first seen this near the fence, inside
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''            if tr is None or tr["reported"] or o["p"] < 0.7 or o["d"] > 0.1 or tr["out_n"] > 0:
                continue
            near = [M for M in self.men if M["tid"] is None''',
    '''            if tr is None or tr["reported"] or o["p"] < 0.7 or o["d"] > 0.1 or tr["out_n"] > 0:
                continue
            if not N_AGAIN or tr["born_in"] <= N_AGAIN_BORN:
                continue
            near = [M for M in self.men if M["tid"] is None''')
open(dst, "w").write(s)
print("written", dst, len(s))
