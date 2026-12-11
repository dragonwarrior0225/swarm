"""v233-style baked agent -> + crossing resolver (SP_N_XRES, off by default = unchanged behaviour).

  python3 n200/mk31.py SRC_AGENT_PY DST_AGENT_PY

Measured 2026-12-09 (trace of seed 228094122865021128183586432120143699526, v233 stage-1 flight): a new man walks past a
reported man standing at the hole; for one frame the two give one box, the joint tracker gives it to the reported track,
and when they part the tracks come out swapped; the new man's track (now on the reported man) is reported at once
(proof 'apart+beside') -> 1 repeat + 1 miss. Before the meeting the two moved differently (one standing, one walking).

The resolver: when two tracks meet (a figure that either could have, one of them left without one = the existing 'mix'
mark), each keeps a snapshot of where it was and how it moved just before. When they part (the existing 'out of a meeting'
test finds both with figures again), both are put on hold ('cross' blocks a report) until N_XRES_S seconds of trail after
parting exist; then each figure's new speed and place are compared with both snapshots, and if the crossed pairing fits
clearly better (by N_XRES_MARGIN) the two tracks swap identities (id, report state, evidence) while each keeps its own
place, trail and speed. The ledger man of a swapped reported track is moved to his figure. Holds end after N_XRES_MAX_S.
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# constants (after the crew-watch constants of the night patrol)
rep('''N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR",''', '''N_XRES = _flag("SP_N_XRES", "0")                                 # resolve two tracks that met and parted by how they moved before
N_XRES_S = float(os.environ.get("SP_N_XRES_S", 1.5))            # ... once this much trail after parting exists
N_XRES_MAX_S = float(os.environ.get("SP_N_XRES_MAX", 4.0))      # ... or give up and release the hold after this long
N_XRES_MARGIN = float(os.environ.get("SP_N_XRES_MARGIN", 0.5))  # ... swap only if the crossed pairing is this much better
N_XRES_STALE_S = float(os.environ.get("SP_N_XRES_STALE", 1.0))  # a rival unseen longer than this is a partner only if no fresher one
N_XRES_ONLYREP = _flag("SP_N_XRES_ONLYREP", "0")                # swap only when one of the two was reported
_XORACLE = None
N_XRES_WP = float(os.environ.get("SP_N_XRES_WP", 0.3))          # weight of the place error (per metre) against the speed error (per m/s)
N_CREW_NEAR_M = float(os.environ.get("SP_N_CREW_NEAR",''')

# 1. snapshot when a meeting starts (before this frame's figure moves the track)
rep('''            if rivals:
                for k2 in rivals:
                    live[k2]["mix"] = tf
                    live[k2]["mix_with"] = tr["id"]
                tr["mix"] = tf
''', '''            if rivals:
                if N_XRES:
                    # the partner: the rival this figure fits best among those seen most lately
                    t2x = live[min(rivals, key=lambda k2: (round(tf - live[k2]["t"], 1) > N_XRES_STALE_S, cost[(i, k2)]))]
                    for a_, b_ in ((tr, t2x), (t2x, tr)):
                        xs = a_.get("xs")
                        if xs is None or xs["part"] != b_["id"] or tf - xs["t_mix"] > N_MIX_KEEP_S:
                            v_ = self._xvel(a_, a_["t"] - N_VEL_S)
                            a_["xs"] = dict(t=a_["t"], xy=a_["xy"].copy(), v=np.zeros(2) if v_ is None else v_, part=b_["id"], t_mix=tf, t0=tf)
                        else:
                            xs["t_mix"] = tf
                for k2 in rivals:
                    live[k2]["mix"] = tf
                    live[k2]["mix_with"] = tr["id"]
                tr["mix"] = tf
''')

# 2. when they part: hold both for the resolver
rep('''                if other:
                    i2, k2 = other[0]
                    margin = cost[(i, k2)] + cost[(i2, k)] - cost[(i, k)] - cost[(i2, k2)]
''', '''                if other:
                    i2, k2 = other[0]
                    margin = cost[(i, k2)] + cost[(i2, k)] - cost[(i, k)] - cost[(i2, k2)]
                    if N_XRES:
                        xa, xb = tr.get("xs"), live[k2].get("xs")
                        if xa is not None and xb is not None and xa["part"] == live[k2]["id"] and xb["part"] == tr["id"]:
                            tr["xwait"] = tf
                            live[k2]["xwait"] = tf
''')

# 3. resolve held pairs once enough trail after parting exists (after this frame's joining, before new tracks are born)
rep('''            self._evidence(tr, o)
            o["tr"] = tr
        for i, o in enumerate(seen):
            if i in join:
                continue
            tr = dict(id=self.next_id,''', '''            self._evidence(tr, o)
            o["tr"] = tr
        if N_XRES:
            self._xres(tf)
        for i, o in enumerate(seen):
            if i in join:
                continue
            tr = dict(id=self.next_id,''')

# the resolver method, put before _evidence
rep('''    @staticmethod
    def _evidence(tr, o):''', '''    _XKEEP = ("xy", "t", "trail", "vel", "mix", "mix_with", "mix_open", "mix_n", "xs", "xwait", "lo_now", "lo_prev", "mid_prev", "dead")

    @staticmethod
    def _xvel(tr, since):
        pts = [(t0, p) for t0, p in tr["trail"] if t0 >= since - 1e-6]
        if len(pts) < 3 or pts[-1][0] - pts[0][0] < 0.9:
            return None
        ts = np.array([t0 for t0, _p in pts]); ps = np.asarray([p for _t0, p in pts])
        tm = ts - ts.mean()
        return (tm[:, None] * (ps - ps.mean(axis=0))).sum(axis=0) / max(1e-6, float((tm * tm).sum()))

    def _xres(self, tf):
        """Two tracks that met and parted: keep or cross their identities by how each moved before the meeting."""
        byid = {tr["id"]: tr for tr in self.tracks if not tr["dead"]}
        done = set()
        for a in list(byid.values()):
            w = a.get("xwait")
            if w is None or a["id"] in done:
                continue
            xa = a.get("xs")
            b = byid.get(xa["part"]) if xa is not None else None
            if b is None or b.get("xwait") is None or b.get("xs") is None or b["xs"]["part"] != a["id"]:
                if tf - w > N_XRES_MAX_S or b is None:
                    a["xwait"] = None
                continue
            done.update((a["id"], b["id"]))
            if tf - w > N_XRES_MAX_S:
                a["xwait"] = b["xwait"] = None
                self.log.append(dict(t=round(tf, 1), what="cross gave up", a=a["id"], b=b["id"]))
                continue
            if a["t"] < tf or b["t"] < tf or tf - w < N_XRES_S:
                continue
            va, vb = self._xvel(a, w), self._xvel(b, w)
            if va is None or vb is None:
                continue
            xb = b["xs"]

            def c(fig_v, fig_xy, snap):
                pred = snap["xy"] + snap["v"] * (tf - snap["t"])
                return float(np.hypot(*(fig_v - snap["v"]))) + N_XRES_WP * float(np.hypot(*(fig_xy - pred)))
            keep = c(va, a["xy"], xa) + c(vb, b["xy"], xb)
            cross = c(vb, b["xy"], xa) + c(va, a["xy"], xb)
            swap = cross < keep - N_XRES_MARGIN
            if N_XRES_ONLYREP and a["reported"] == b["reported"]:
                swap = False
            if _XORACLE is not None:                  # replay probe only: the truth decides
                swap = bool(_XORACLE(a, b))
            self.log.append(dict(t=round(tf, 1), what="cross", a=a["id"], b=b["id"], t0=min(xa["t0"], xb["t0"]), keep=round(keep, 2), cross=round(cross, 2), swap=bool(swap),
                                 rep=[bool(a["reported"]), bool(b["reported"])]))
            if swap:
                pa = {k: v for k, v in a.items() if k not in self._XKEEP}
                pb = {k: v for k, v in b.items() if k not in self._XKEEP}
                for k in pa:
                    a.pop(k, None)
                for k in pb:
                    b.pop(k, None)
                a.update(pb)
                b.update(pa)
                for M in self.men:
                    for t_ in (a, b):
                        if M["tid"] == t_["id"]:
                            M["xy"] = t_["xy"].copy()
                            M["t"] = tf
            a["xwait"] = b["xwait"] = None
            a["xs"] = b["xs"] = None

    @staticmethod
    def _evidence(tr, o):''')

# 4. no report while a meeting is being resolved
rep('''            elif tr["entry"] and tr["out_n"] >= 2:
                why = None                          # followed in from outside the fence: a new man''', '''            elif N_XRES and tr.get("xwait") is not None:
                why = "cross"                       # just parted from another track: wait until it is known which is which
            elif tr["entry"] and tr["out_n"] >= 2:
                why = None                          # followed in from outside the fence: a new man''')
open(dst, "w").write(s)
print("wrote", dst, len(s))
