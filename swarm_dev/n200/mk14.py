"""night_src13 -> night_src14: who-is-who fixes for the 2nd / 3rd / 4th man of a crew (all off by default).

  python3 n200/mk14.py n200/night_src13.py n200/night_src14.py

SP_N_COVIS=1   a figure followed without a break that stood in one picture with a reported man (himself followed) is
               not that man, for as long as it is followed: remembered, where v213 knew it only on that one frame.
SP_N_REARM=1   "followed in from outside the fence" starts again from any frame that shows the figure surely outside:
               a man waiting his turn outside crouches and is lost for seconds at a time, which no longer costs him
               the proof once he is found again still outside.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_COVIS = int(os.environ.get("SP_N_COVIS", 0))                  # 1: a figure seen beside a reported man is not him, while followed; 2: also beside one taken up again
N_COVIS_GAP_PX = float(os.environ.get("SP_N_COVIS_PX", 6.0))    # ... their boxes this far apart in the picture
N_REARM = _flag("SP_N_REARM", "0")                             # "followed in from outside" starts again at any frame surely outside
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

# a break in a track: what was known of the figure by following it is void
rep('''                tr["entry"] = False                 # not followed without a break: no longer known to have come in
''',
    '''                tr["entry"] = False                 # not followed without a break: no longer known to have come in
                if tr.get("notmen"):
                    tr["notmen"] = set()
                if N_REARM:
                    tr["out_n"] = 0
''')

rep('''        if p >= 0.4 and p > d and o["in_hi"] <= -N_OUT_M:
            tr["out_n"] += 1
''',
    '''        if p >= 0.4 and p > d and o["in_hi"] <= -N_OUT_M:
            tr["out_n"] += 1
            if N_REARM and not tr["entry"] and not tr["reported"]:
                tr["entry"], tr["out_n"], tr["born_in"] = True, 1, o["inb"]
''')

# the ledger marks which figures of this frame are reported men followed; the others in the picture are not those men
rep('''        for M in self.men:
            if M["tid"] is not None and self._track(M["tid"]) is None:
                M["tid"] = None
''',
    '''        for M in self.men:
            if M["tid"] is not None and self._track(M["tid"]) is None:
                M["tid"] = None
        if N_COVIS:
            known = [o for o in seen if o["tr"] is not None and o["tr"]["reported"] and o["tr"]["man"] is not None
                     and o["p"] >= 0.5 and o["p"] > 2.0 * o["d"] and (N_COVIS >= 2 or not o["tr"].get("again"))]
            for q in seen:
                tr = q["tr"]
                if tr is None or tr["reported"] or q["p"] < 0.4 or q["p"] <= q["d"]:
                    continue
                for o in known:
                    a, b = o["box"], q["box"]
                    if max(a[0], b[0]) - min(a[2], b[2]) >= N_COVIS_GAP_PX or max(a[1], b[1]) - min(a[3], b[3]) >= N_COVIS_GAP_PX:
                        tr.setdefault("notmen", set()).add(o["tr"]["man"])
''')

rep('''            tr["reported"], tr["rep_t"], tr["man"] = True, M["rep_t"], M["id"]
            M["tid"] = tr["id"]
''',
    '''            tr["reported"], tr["rep_t"], tr["man"] = True, M["rep_t"], M["id"]
            tr["again"] = True
            M["tid"] = tr["id"]
''')

rep('''        for M in self.men:
            if M["tid"] == tr["id"]:
                return True
            if M["seen"] == self.frame_id:
                continue
''',
    '''        notmen = tr.get("notmen") or ()
        for M in self.men:
            if M["tid"] == tr["id"]:
                return True
            if M["seen"] == self.frame_id or M["id"] in notmen:
                continue
''')
open(dst, "w").write(s)
import py_compile
py_compile.compile(dst, doraise=True)
print("wrote", dst)
