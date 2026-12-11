"""night_src9.py (v208) -> night_src10.py (v209): men standing together are reported together, on one frame.

Why: seen from 60-90 m, the men of a crew bunched at the way in are 1-3 m apart and a figure's place along the sight line is
only sure to a few metres, so tracks swap between them from frame to frame. Reporting them one by one on different frames
then reports one man twice and never reports another (all three repeats of the v208 run on 50 night seeds). Separate boxes
on ONE frame are separate men whatever the tracks say."""
s = open("n200/night_src9.py").read()

def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:70])
    s = s.replace(old, new)

sub('''N_REPORT_AGE = 0.33                                            # a report is pressed only while its frame is this fresh
''', '''N_REPORT_AGE = 0.33                                            # a report is pressed only while its frame is this fresh
N_SYNC = _flag("SP_N_SYNC", "1")                               # v209: men standing together are reported on one frame
N_GROUP_M = float(os.environ.get("SP_N_GROUP", 7.0))           # ... figures this near each other (in a chain) are together
N_SYNC_WAIT_S = float(os.environ.get("SP_N_SYNC_WAIT", 14.0))  # ... and one of them waits this long for such a frame
N_SYNC_GAP_S = 1.6                                             # a figure of the group not in this frame, seen this lately, is still there
''')

# ---------------------------------------------------------------- reset
sub('''        self.anchor_idx = None
        self.anchor_dir = 0
        self.hold_used = 0.0''', '''        self.anchor_idx = None
        self.anchor_dir = 0
        self.rest = None              # a group half reported: (frame id, how many done, how many figures, where)
        self.hold_used = 0.0''')

# ---------------------------------------------------------------- choose
a = s.index("            o[\"why\"] = why\n            if why is None:\n                cands.append((o[\"r\"], id(o), o))")
b = s.index("    def _attend(self, seen, tf):")
s = s[:a] + '''            o["why"] = why
            if why is None:
                cands.append((o["r"], id(o), o))
                if tr.get("ready") is None:
                    tr["ready"] = tf
        cands.sort()
        if not N_SYNC:
            self.queue = [(self.frame_id, o) for _r, _i, o in cands[:2]]
            return
        # v209. Every figure of this frame that is a man, reported or not, and the groups they stand in.
        men = [o for o in seen if o["tr"] is not None and o["c"] == 0 and o["p"] >= 0.35 and o["p"] > o["d"]
               and not self._doglike(o["tr"])]
        lately = [tr for tr in self.tracks if not tr["dead"] and not tr["reported"] and tr["hits"] >= 2 and tr["sum_p"] > 2.0 * tr["sum_d"]
                  and 0.0 < tf - tr["t"] <= N_SYNC_GAP_S and not any(o["tr"] is tr for o in seen)]

        def group(o):
            grp, edge = [o], [o]
            while edge:
                e = edge.pop()
                for q in men:
                    if not any(q is z for z in grp) and float(np.hypot(*(q["xy"] - e["xy"]))) <= N_GROUP_M:
                        grp.append(q)
                        edge.append(q)
            return grp

        queue, rest = [], None
        if self.rest is not None:
            # the rest of a group begun on the last frame: as many figures as then, taken in their order across the
            # picture (which the tracks' swapping does not change); the ones further along are not yet reported
            fid, n_done, size, where = self.rest
            self.rest = None
            if fid == self.frame_id - 1:
                seed = next((o for o in men if float(np.hypot(*(o["xy"] - where))) <= N_GROUP_M), None)
                grp = sorted(group(seed), key=lambda q: q["box"][0]) if seed is not None else []
                todo = grp[n_done:]
                if len(grp) == size and todo and all(self._fit(q, seen, hag) for q in todo):
                    for q in todo[:2]:
                        q["why"], q["proof"], q["force"] = None, "together", True
                    queue = todo[:2]
                    for q in grp[:n_done]:
                        q["tr"]["reported"] = True      # whatever the tracks did, the first ones are reported
                    if len(todo) > 2:
                        rest = (self.frame_id, n_done + 2, size, where)
        if not queue:
            for _r, _i, o in cands:
                grp = group(o)
                hidden = any(float(np.hypot(*(tr["xy"] - q["xy"]))) <= N_GROUP_M for tr in lately for q in grp)
                if len(grp) == 1 and not hidden:
                    queue = [o]                              # a man alone: as before
                    break
                mixed = any(q["tr"]["reported"] for q in grp)
                if not mixed and not hidden and all(q.get("why") is None for q in grp):
                    grp.sort(key=lambda q: q["box"][0])
                    for q in grp[:2]:
                        q["proof"] = "together"
                    queue = grp[:2]
                    if len(grp) > 2:
                        rest = (self.frame_id, 2, len(grp), np.mean(np.asarray([q["xy"] for q in grp]), axis=0))
                    break
                if tf - o["tr"]["ready"] > N_SYNC_WAIT_S:
                    queue = [o]                              # waited long enough for the others
                    o["proof"] = (o.get("proof") or "") + "+late"
                    break
                o["why"] = "wait"
        self.rest = rest
        self.queue = [(self.frame_id, o) for o in queue]

    def _fit(self, o, seen, hag):
        """A box fit to report as it stands on this frame (what the track behind it has shown aside)."""
        x0, y0, x1, y1 = o["box"]
        return (o["s"] >= N_REP and y1 - y0 >= N_MIN_PX and not (x0 < 3 or y0 < 3 or x1 > N_W - 3 or y1 > N_H - 3)
                and o["d"] <= 0.1 and N_TALL_M <= o["hm"] <= N_MAX_MAN_M and (x1 - x0) * N_PIX * o["r"] <= N_MAX_WIDE_M
                and o["in_lo"] >= N_INSIDE_M and float(np.hypot(*o["xy"])) >= DOCK_EXCLUDE_M and 8.0 <= hag <= 23.0
                and not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen))

''' + s[b:]

# ---------------------------------------------------------------- report: a figure of a group is reported whatever its track's flag
sub('''        self.queue.pop(0)
        tr = o["tr"]
        if tr["reported"]:
            return
''', '''        self.queue.pop(0)
        tr = o["tr"]
        if tr["reported"] and not o.get("force"):
            return
''')
open("n200/night_src10.py", "w").write(s)
print("written", len(s))
