"""night_src28 -> night_src29: the sideways look's stuck clock reads the final decision of the frame.

  python3 n200/mk29.py n200/night_src28.py n200/night_src29.py

In src24-28 the clock ran in the first pass of _choose, where a figure that the sync step later sends to 'wait' is still a
candidate (why None) and reset the clock; held figures that flicker to candidate did the same, so the clock rarely reached
SP_N_CS_WAIT s and no move fired in smoke flights. Now, after the sync step, every unreported figure near the crew whose
final why is mixed / crowded / held / wait / big keeps (or starts) its clock; only a figure queued for a report resets it;
other blockers (score, small, fence, ...) leave it as it is.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''            if N_CREW_SIDE and N_CREW and self.men and self.stage == "lighthouse":
                if why in ("mixed", "crowded", "held", "wait", "big"):
                    if tr.get("stuck") is None:
                        tr["stuck"] = tf
                    elif tf - tr["stuck"] >= N_CS_WAIT_S and self.side_req is None:
                        base = self._crew_base()
                        if float(np.min(np.hypot(*(base - o["xy"]).T))) <= N_CREW_R_M:
                            self.side_req = tf
                elif why is None:
                    tr["stuck"] = None
''', '')
rep('''        self.rest = rest
''', '''        self.rest = rest
        if N_CREW_SIDE and N_CREW and self.men and self.stage == "lighthouse":
            queued = {id(o) for o in queue}
            base = None
            for o in seen:
                tr = o["tr"]
                if tr is None or tr["reported"] or o["c"] != 0:
                    continue
                if id(o) in queued:
                    tr["stuck"] = None
                elif o.get("why") in ("mixed", "crowded", "held", "wait", "big"):
                    if tr.get("stuck") is None:
                        tr["stuck"] = tf
                    elif tf - tr["stuck"] >= N_CS_WAIT_S and self.side_req is None:
                        base = self._crew_base() if base is None else base
                        if float(np.min(np.hypot(*(base - o["xy"]).T))) <= N_CREW_R_M:
                            self.side_req = tf
''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
