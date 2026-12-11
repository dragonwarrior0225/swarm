"""night_src16 -> night_src17: a new man standing beside the reported men of his group does not wait (off by default).

  python3 n200/mk17.py n200/night_src16.py n200/night_src17.py

SP_N_NOWAIT=1  a man followed in from outside the fence (proof "entry") who stands in a group with reported men is
               reported at once when every reported man of the group is a followed, sure figure of this same frame and
               stands apart from him in the picture: he is none of them. (Until now he waited up to SP_N_SYNC_WAIT
               seconds for a frame that a group with a reported man in it can never give, and was often too small by
               then.)
SP_N_NOWAIT=2  the same for a man free to report on any proof ("apart" as well).
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_NOWAIT = int(os.environ.get("SP_N_NOWAIT", 0))                # 1: a man followed in, beside the reported men of his group, does not wait; 2: any free man
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''                if tf - o["tr"]["ready"] > N_SYNC_WAIT_S:
                    queue = [o]                              # waited long enough for the others
                    o["proof"] = (o.get("proof") or "") + "+late"
                    break
                o["why"] = "wait"
''',
    '''                if tf - o["tr"]["ready"] > N_SYNC_WAIT_S:
                    queue = [o]                              # waited long enough for the others
                    o["proof"] = (o.get("proof") or "") + "+late"
                    break
                if N_NOWAIT and mixed and not hidden and self._beside(o, grp):
                    queue = [o]                              # none of the reported men he stands with: no frame to wait for
                    o["proof"] = (o.get("proof") or "") + "+beside"
                    break
                o["why"] = "wait"
''')

rep('''    def _fit(self, o, seen, hag):''',
    '''    def _beside(self, o, grp):
        """Every reported man of the group is a followed, sure figure of this frame and stands apart from this one in
        the picture, and nobody else of the group is still to come: he is none of them."""
        if N_NOWAIT < 2 and not (o.get("proof") or "").startswith("entry"):
            return False
        a = o["box"]
        for q in grp:
            if q is o:
                continue
            tr = q["tr"]
            if not tr["reported"]:
                continue
            b = q["box"]
            if tr["man"] is None or tr.get("again") or q["p"] < 0.5 or q["p"] <= 2.0 * q["d"]:
                return False
            if max(a[0], b[0]) - min(a[2], b[2]) < N_COVIS_GAP_PX and max(a[1], b[1]) - min(a[3], b[3]) < N_COVIS_GAP_PX:
                return False
        return True

    def _fit(self, o, seen, hag):''')
open(dst, "w").write(s)
print("written", dst, len(s))
