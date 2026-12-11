"""night_src15b -> night_src16: a reported man taken up again keeps his place in the ledger (off by default).

  python3 n200/mk16.py n200/night_src15b.py n200/night_src16.py

SP_N_AGREF=1  a reported man taken up again where he stood (the "again" rule) is followed in the ledger from there on,
              as he was before he was lost: his place and time are kept current, so a figure far from him is no longer
              "perhaps him" just because much time has passed since the ledger last saw him.
SP_N_ONEM=1   counting figures against reported men (_one_more): the figure of a reported man counts whatever its height
              (a reported man who crouches or hides is still a man standing there).
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_AGREF = int(os.environ.get("SP_N_AGREF", 0))                  # 1: a man taken up again is followed in the ledger from there
N_AGREF_M = float(os.environ.get("SP_N_AGREF_M", 99.0))         # ... if he stands within this of where the ledger had him
N_ONEM = int(os.environ.get("SP_N_ONEM", 0))                    # 1: a reported man's figure counts as a figure whatever its height
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''            M = near[0]
            tr["reported"], tr["rep_t"], tr["man"] = True, M["rep_t"], M["id"]
            tr["again"] = True
            M["tid"] = tr["id"]
''',
    '''            M = near[0]
            tr["reported"], tr["rep_t"], tr["man"] = True, M["rep_t"], M["id"]
            tr["again"] = True
            M["tid"] = tr["id"]
            if N_AGREF and float(np.hypot(*(o["xy"] - M["xy"]))) <= N_AGREF_M:
                M["xy"], M["t"] = o["xy"].copy(), tf
                M["seen"] = self.frame_id
''')

rep('''        figs = [q for q in seen if q["tr"] is not None and q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
''',
    '''        figs = [q for q in seen if q["tr"] is not None
                and ((q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0)
                     or (N_ONEM and q["tr"]["reported"] and q["tr"]["man"] is not None and max(q["p"], q["d"]) >= 0.4))
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
''')
# --- the agent's middle estimate of how far inside the fence a figure stands is exact to half a metre (logged flights:
# 98 % of figures it puts 0.5 m outside are outside, 99.4 % of those it puts 1 m inside are inside); the two ends of
# the sight-line doubt that the rules used are far wider than that.
rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_OUT_MID = float(os.environ.get("SP_N_OUT_MID", 0.0))          # > 0: outside the fence = the middle estimate this far outside
N_IN_MID = float(os.environ.get("SP_N_IN_MID", 0.0))            # > 0: inside = the middle estimate this far inside (and the frame before, half of it)
N_DEBUG = _flag("SP_N_DEBUG", "0")''')
rep('''        if p >= 0.4 and p > d and o["in_hi"] <= -N_OUT_M:
''',
    '''        if p >= 0.4 and p > d and (o["inb"] <= -N_OUT_MID if N_OUT_MID > 0.0 else o["in_hi"] <= -N_OUT_M):
''')
rep('''        tr["lo_prev"], tr["lo_now"] = tr["lo_now"], o["in_lo"]
''',
    '''        tr["lo_prev"], tr["lo_now"] = tr["lo_now"], o["in_lo"]
        tr["mid_prev"], tr["mid_now"] = tr.get("mid_now", -9.0), o["inb"]
''')
rep('''            elif o["in_lo"] < N_INSIDE_M or tr["lo_prev"] < 0.0:
''',
    '''            elif ((o["inb"] < N_IN_MID or tr.get("mid_prev", -9.0) < 0.5 * N_IN_MID) if N_IN_MID > 0.0
                  else (o["in_lo"] < N_INSIDE_M or tr["lo_prev"] < 0.0)):
''')
rep('''                and o["in_lo"] >= N_INSIDE_M and float(np.hypot(*o["xy"])) >= DOCK_EXCLUDE_M and 8.0 <= hag <= 23.0
''',
    '''                and (o["inb"] >= N_IN_MID if N_IN_MID > 0.0 else o["in_lo"] >= N_INSIDE_M)
                and float(np.hypot(*o["xy"])) >= DOCK_EXCLUDE_M and 8.0 <= hag <= 23.0
''')
# --- counting: more clean sure figures in one frame than reported men who can be among them
rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_COUNT = int(os.environ.get("SP_N_COUNT", 0))                  # 1: more figures in one frame than reported men who can be among them: the furthest from those men are new
N_COUNT_M = float(os.environ.get("SP_N_COUNT_M", 4.0))          # ... further by this much than the first figure left to them
N_DEBUG = _flag("SP_N_DEBUG", "0")''')
rep('''    @staticmethod
    def _doglike(tr):
''',
    '''    def _count_pick(self, o, seen, tf):
        """More clean sure figures in this frame than reported men who can be among them: that many of the figures
        not yet reported are new men, and they are the ones furthest from where those reported men last stood."""
        figs = [q for q in seen if q["tr"] is not None
                and ((q["p"] >= N_SURE_P and q["p"] > 2.0 * q["d"] and q["hm"] >= 1.0)
                     or (q["tr"]["reported"] and q["tr"]["man"] is not None and max(q["p"], q["d"]) >= 0.4))
                and not any(z is not q and _iou(z["box"], q["box"]) > 0.15 for z in seen)]
        if not any(q is o for q in figs):
            return False
        unrep = [q for q in figs if not q["tr"]["reported"]]
        here = set(q["tr"]["man"] for q in figs if q["tr"]["reported"] and q["tr"]["man"] is not None)
        can = [M for M in self.men if M["id"] not in here and M["seen"] != self.frame_id
               and any(float(np.hypot(*(q["xy"] - M["xy"]))) <= N_REACH_M + N_REACH_R * q["r"] + N_V_RUN * max(0.0, tf - M["t"])
                       for q in unrep)]
        extra = len(unrep) - len(can)
        if extra <= 0 or not can:
            return False

        def near(q):
            return min(float(np.hypot(*(q["xy"] - M["xy"]))) for M in can)

        order = sorted(unrep, key=near, reverse=True)
        k = next(i for i, q in enumerate(order) if q is o)
        if k >= extra:
            return False
        return extra >= len(order) or near(o) - near(order[extra]) >= N_COUNT_M

    @staticmethod
    def _doglike(tr):
''')
rep('''            elif self._explained(tr, o["xy"], o["r"], tf) and not self._one_more(o, seen, tf):
                why = "held"
''',
    '''            elif self._explained(tr, o["xy"], o["r"], tf) and not self._one_more(o, seen, tf):
                why = "held"
                if N_COUNT and self._count_pick(o, seen, tf):
                    why = None
                    o["proof"] = "count"
''')
open(dst, "w").write(s)
import py_compile
py_compile.compile(dst, doraise=True)
print("wrote", dst)
