"""night_src14 -> night_src15: a tracker that keeps two men apart when one walks past the other (off by default).

  python3 n200/mk15.py n200/night_src14.py n200/night_src15.py

SP_N_TRK=1   figures are joined to tracks all at once (the cheapest joining of the whole frame, not nearest first), each
             track is looked for where its own speed would have taken it, and two tracks that fall into one detection
             (one man behind the other) both go on at their own speed until the picture shows two figures again. A
             track that came out of such a meeting with too little to choose between the two ways of joining
             (SP_N_MIX_MARGIN) is no longer known to be the man it was: it loses "followed in from outside" and what it
             was seen beside.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_TRK = int(os.environ.get("SP_N_TRK", 0))                      # 1: the joint, speed-aware tracker
N_COAST_S = float(os.environ.get("SP_N_COAST_S", 2.5))          # a track goes on at its own speed this long unseen
N_VEL_S = float(os.environ.get("SP_N_VEL_S", 2.5))              # its speed is taken over this much of its trail
N_VEL_MAX = float(os.environ.get("SP_N_VEL_MAX", 2.2))          # a walking man; a faster figure is followed without a forecast
N_MIX_MARGIN = float(os.environ.get("SP_N_MIX_MARGIN", 1.0))    # two tracks out of one detection: this much between the two ways of joining them
N_MIX_KEEP_S = float(os.environ.get("SP_N_MIX_KEEP", 4.0))      # a track hidden behind another man lives this long
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''    def _associate(self, seen, tf):
        """Follow each figure from frame to frame: a track is one figure seen again within a few seconds, a step away."""
        live = [tr for tr in self.tracks if not tr["dead"]]
''',
    '''    def _associate(self, seen, tf):
        """Follow each figure from frame to frame: a track is one figure seen again within a few seconds, a step away."""
        if N_TRK:
            return self._associate2(seen, tf)
        live = [tr for tr in self.tracks if not tr["dead"]]
''')

rep('''    @staticmethod
    def _evidence(tr, o):
''',
    '''    @staticmethod
    def _best_joining(cost, dets, trks):
        """The cheapest joining of some detections to some tracks (each at most once), most joined first. Worked out
        over the sets of tracks already taken, so a knot of six figures and seven tracks costs a few milliseconds."""
        bit = {k: 1 << j for j, k in enumerate(trks)}
        dp = {0: (0, 0.0, ())}
        for i in dets:
            nxt = {}
            for mask, (n, neg, got) in dp.items():
                old = nxt.get(mask)
                if old is None or (n, neg) > old[:2]:
                    nxt[mask] = (n, neg, got)
                for k in trks:
                    c = cost.get((i, k))
                    if c is None or mask & bit[k]:
                        continue
                    m2 = mask | bit[k]
                    old = nxt.get(m2)
                    if old is None or (n + 1, neg - c) > old[:2]:
                        nxt[m2] = (n + 1, neg - c, got + ((i, k),))
            dp = nxt
        return dict(max(dp.values(), key=lambda v: v[:2])[2])

    def _forecast(self, tr, tf):
        dt = max(0.0, tf - tr["t"])
        return tr["xy"] + tr["vel"] * min(dt, N_COAST_S)

    def _associate2(self, seen, tf):
        """The joint tracker: every track is looked for where its own speed would have taken it, and the frame's
        figures are joined to the tracks all at once, the cheapest way."""
        live = [tr for tr in self.tracks if not tr["dead"]]
        cost = {}
        for i, o in enumerate(seen):
            for k, tr in enumerate(live):
                dt = max(0.0, tf - tr["t"])
                gate = min(N_GATE_MAX, N_GATE_M + N_GATE_R * o["r"] + N_GATE_V * dt)
                e = o["xy"] - self._forecast(tr, tf)
                al = abs(float(e @ o["g"]))
                ac = abs(float(e[0] * o["g"][1] - e[1] * o["g"][0]))
                if al <= gate and ac <= N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + N_GATE_V * dt:
                    cost[(i, k)] = math.hypot(ac / (0.3 + 0.004 * o["r"]), al / (1.0 + 0.015 * o["r"]))
        # the joining is worked out one knot of figures and tracks at a time
        join = {}
        todo_o = set(i for i, _k in cost)
        while todo_o:
            dets, trks, edge = [todo_o.pop()], [], None
            grew = True
            while grew:
                grew = False
                for (i, k) in cost:
                    if i in dets and k not in trks:
                        trks.append(k)
                        grew = True
                    if k in trks and i not in dets:
                        dets.append(i)
                        todo_o.discard(i)
                        grew = True
            if len(dets) <= 6 and len(trks) <= 7:
                join.update(self._best_joining(cost, sorted(dets), sorted(trks)))
            else:
                used = set()
                for c, i, k in sorted((c, i, k) for (i, k), c in cost.items() if i in dets):
                    if i not in join and k not in used:
                        join[i] = k
                        used.add(k)
        taken = set(join.values())
        for i, k in join.items():
            tr, o = live[k], seen[i]
            # another track that would have had this figure, and has none: one man behind the other
            rivals = [k2 for k2 in range(len(live)) if k2 != k and k2 not in taken and (i, k2) in cost
                      and tf - live[k2]["t"] <= N_MIX_KEEP_S]
            dt = tf - tr["t"]
            step = float(np.hypot(*(o["xy"] - tr["xy"])))
            e = o["xy"] - tr["xy"]
            broken = (dt > N_ENTRY_GAP_S or step > 1.5 + N_GATE_R * o["r"] + 2.5 * dt
                      or abs(float(e[0] * o["g"][1] - e[1] * o["g"][0])) > N_SIDE_GATE_M + N_SIDE_GATE_R * o["r"] + 2.2 * dt)
            if rivals:
                for k2 in rivals:
                    live[k2]["mix"] = tf
                    live[k2]["mix_with"] = tr["id"]
                tr["mix"] = tf
                if any(live[k2]["hits"] >= N_MIXED_HITS and live[k2]["sum_p"] > 2.0 * live[k2]["sum_d"]
                       and tf - live[k2]["t"] <= N_MIXED_S for k2 in rivals):
                    o["mixed"] = True              # two men in one box: whom a report of it would count for is not known
            # out of a meeting: was there enough to choose between the two ways of joining?
            was = tr.get("mix")
            if was is not None and not rivals and tf - was <= N_MIX_KEEP_S and tr.get("mix_open", True):
                other = [(i2, k2) for i2, k2 in join.items() if k2 != k and live[k2].get("mix") is not None
                         and tf - live[k2]["mix"] <= N_MIX_KEEP_S and (i, k2) in cost and (i2, k) in cost]
                if other:
                    i2, k2 = other[0]
                    margin = cost[(i, k2)] + cost[(i2, k)] - cost[(i, k)] - cost[(i2, k2)]
                    for t2 in (tr, live[k2]):
                        t2["mix_open"] = False
                        t2["mix_n"] = t2.get("mix_n", 0) + 1
                        if margin < N_MIX_MARGIN:
                            t2["unsure"] = tf
                            if not t2["reported"]:
                                t2["entry"] = False
                                t2["notmen"] = set()
                                if N_REARM:
                                    t2["out_n"] = 0
            if rivals:
                tr["mix_open"] = True
            if broken and not rivals and (was is None or tf - was > N_MIX_KEEP_S):
                tr["entry"] = False
                if tr.get("notmen"):
                    tr["notmen"] = set()
                if N_REARM:
                    tr["out_n"] = 0
            tr["xy"] = o["xy"].copy()
            tr["t"] = tf
            if dt > N_COAST_S:
                tr["trail"] = []
            tr["trail"].append((tf, o["xy"].copy()))
            del tr["trail"][:-12]
            if not rivals:
                # its speed: the straight line through the last seconds of its trail
                pts = [(t0, p) for t0, p in tr["trail"] if tf - t0 <= N_VEL_S]
                if len(pts) >= 3 and pts[-1][0] - pts[0][0] >= 0.9:
                    ts = np.array([t0 for t0, _p in pts]) - tf
                    ps = np.asarray([p for _t0, p in pts])
                    tm = ts - ts.mean()
                    v = (tm[:, None] * (ps - ps.mean(axis=0))).sum(axis=0) / max(1e-6, float((tm * tm).sum()))
                    sp = float(np.hypot(*v))
                    tr["vel"] = v if sp <= N_VEL_MAX else np.zeros(2)
                else:
                    tr["vel"] = np.zeros(2)
            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in join:
                continue
            tr = dict(id=self.next_id, xy=o["xy"].copy(), t=tf, born=tf, trail=[(tf, o["xy"].copy())], vel=np.zeros(2), hits=0,
                      tall=0, sum_p=0.0, sum_d=0.0, best=0.0, reported=False, rep_t=None, dead=False, man=None,
                      inb=o["inb"], born_in=o["inb"], out_n=0, entry=True, cool=0.0, rec=[], lo_now=-9.0, lo_prev=-9.0)
            self.next_id += 1
            self._evidence(tr, o)
            self.tracks.append(tr)
            o["tr"] = tr
        for tr in self.tracks:
            if tr["dead"]:
                continue
            keep = N_CHAIN_S if tr["reported"] else N_TRACK_GAP_S
            if tr.get("mix") is not None and tf - tr["mix"] <= 1.1:
                keep = max(keep, N_MIX_KEEP_S)
            if tf - tr["t"] > keep:
                tr["dead"] = True
        if len(self.tracks) > 400:
            self.tracks = [tr for tr in self.tracks if not tr["dead"]]

    @staticmethod
    def _evidence(tr, o):
''')
rep('''            elif any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen):
                why = "crowded"
''',
    '''            elif any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen):
                why = "crowded"
            elif o.get("mixed") and N_TRK >= 1 and N_MIXED_HOLD:
                why = "mixed"
''')
rep('''                and not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen))
''',
    '''                and not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen)
                and not (o.get("mixed") and N_TRK >= 1 and N_MIXED_HOLD))
''')
rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_MIXED_HOLD = _flag("SP_N_MIXED_HOLD", "1")                   # a box two tracks fall into is not reported
N_MIXED_HITS = int(os.environ.get("SP_N_MIXED_HITS", 2))        # ... the other track having been found a person this often
N_MIXED_S = float(os.environ.get("SP_N_MIXED_S", 2.0))          # ... and seen this lately
N_DEBUG = _flag("SP_N_DEBUG", "0")''')
open(dst, "w").write(s)
import py_compile
py_compile.compile(dst, doraise=True)
print("wrote", dst)
