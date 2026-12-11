"""night_src21 -> night_src22: the joint tracker joins a figure to a track only when the fit is worth it (off by default).

  python3 n200/mk22.py n200/night_src21.py n200/night_src22.py

The joint tracker (SP_N_TRK=1) joins as many figures to tracks as it can, and only then looks at the cost. When a reported
man is missed for a frame and a new man shows beside him, the new man's figure is joined to the reported man's track: the
new man counts as reported (never reported: a miss) and the reported man, found again on a fresh track, is often reported
a second time (a repeat). Replay of the 880 fresh v223 flights: 10 of 45 misses are such hijacks (dbg/an1207/swap_k223.py).
SP_N_JOINB=B (> 0): the joining with the highest sum of (bonus - cost) wins, bonus B for a track nobody was reported on
and SP_N_JOINB_REP for a reported man's track (default: B). A figure whose best fit costs more than the bonus starts a
new track instead (the standard birth-versus-continuation choice of multi-target tracking).
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_MIX_MARGIN = float(os.environ.get("SP_N_MIX_MARGIN", 1.0))''',
    '''N_JOIN_B = float(os.environ.get("SP_N_JOINB", 0.0))             # > 0: join a figure to a track only when bonus - cost pays (0: most joined first)
N_JOIN_B_REP = float(os.environ.get("SP_N_JOINB_REP", -1.0))     # ... the bonus for a reported man's track (< 0: the same)
N_MIX_MARGIN = float(os.environ.get("SP_N_MIX_MARGIN", 1.0))''')

rep('''    def _forecast(self, tr, tf):''',
    '''    @staticmethod
    def _best_joining_b(cost, dets, trks, bonus):
        """The joining of some detections to some tracks (each at most once) with the highest sum of bonus - cost."""
        bit = {k: 1 << j for j, k in enumerate(trks)}
        dp = {0: (0.0, ())}
        for i in dets:
            nxt = {}
            for mask, (val, got) in dp.items():
                old = nxt.get(mask)
                if old is None or val > old[0]:
                    nxt[mask] = (val, got)
                for k in trks:
                    c = cost.get((i, k))
                    if c is None or mask & bit[k] or c >= bonus[k]:
                        continue
                    m2 = mask | bit[k]
                    v2 = val + bonus[k] - c
                    old = nxt.get(m2)
                    if old is None or v2 > old[0]:
                        nxt[m2] = (v2, got + ((i, k),))
            dp = nxt
        return dict(max(dp.values(), key=lambda v: v[0])[1])

    def _forecast(self, tr, tf):''')

rep('''            if len(dets) <= 6 and len(trks) <= 7:
                join.update(self._best_joining(cost, sorted(dets), sorted(trks)))
            else:
                used = set()
                for c, i, k in sorted((c, i, k) for (i, k), c in cost.items() if i in dets):
                    if i not in join and k not in used:''',
    '''            if N_JOIN_B > 0.0:
                bonus = {k: (N_JOIN_B_REP if (N_JOIN_B_REP >= 0.0 and live[k]["reported"]) else N_JOIN_B) for k in trks}
            if len(dets) <= 6 and len(trks) <= 7:
                if N_JOIN_B > 0.0:
                    join.update(self._best_joining_b(cost, sorted(dets), sorted(trks), bonus))
                else:
                    join.update(self._best_joining(cost, sorted(dets), sorted(trks)))
            else:
                used = set()
                for c, i, k in sorted((c, i, k) for (i, k), c in cost.items() if i in dets):
                    if N_JOIN_B > 0.0 and c >= bonus[k]:
                        continue
                    if i not in join and k not in used:''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
