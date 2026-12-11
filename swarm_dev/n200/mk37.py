"""v253 = SRC + by day: every man in a close-up is read, not only the one it was aimed at (2026-12-09: of 62 crew men
the day patrol never reported on 865 logged seeds, 32 stood whole in a mate's close-up). The men in one picture are
different men, so (a) a man in the picture with a plainly better look at a reported man keeps him, and the others in the
picture are weighed without him; (b) a whole, surely scored bystander who is plainly new is reported on that same picture.
   python3 n200/mk37.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


rep("DOCK_DAY_M = 0.3 ", """BYSTAND = _flag("SP_BYSTAND", "1")                                # by day: the other men in a close-up are read too
BY_REPORT = _flag("SP_BY_REPORT", "1")                           # ... and a plainly new one is reported on that picture
BY_P = float(os.environ.get("SP_BY_P", 0.85))                    # ... scored at least this by the close-up net
BY_NEW_P = float(os.environ.get("SP_BY_NEW_P", 0.25))            # ... and no reported man this likely to be him
BY_OWN_D = float(os.environ.get("SP_BY_OWN_D", 0.35))            # a look this near a reported man is a claim on him ...
BY_MARGIN = float(os.environ.get("SP_BY_MARGIN", 0.1))           # ... that beats another's in the picture by this much
BY_MIN_H_PX, BY_EDGE_PX, BY_SAME_IOS, BY_RANGE_M, BY_MAX = 30.0, 6.0, 0.3, 25.0, 3
DOCK_DAY_M = 0.3 """)
rep('''def _box_gap(a, b):
''', '''def _ios(a, b):
    """Overlap of two boxes over the smaller one's area."""
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    m = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return w * h / m if m > 0 else 0.0


def _box_gap(a, b):
''')
rep("""        self.report_info = []
        self.zoom_log = []
""", """        self.report_info = []
        self.zoom_log = []
        self.report_queue = []            # reports waiting for the button: (box, log entry), all on the close-up shown
        self.report_entry = None
        self.by_now = None                # the other men in the close-up being read
        self.by_looks = None
        self.by_skipped = []
        self.main_emb = None
""")
rep('''    def _identity(self, tr, emb):
        """Who a confirmed sighting is: (man index, None for a new man, or "unsure" to look again; why)."""
''', '''    def _identity(self, tr, emb, skip=()):
        """Who a confirmed sighting is: (man index, None for a new man, or "unsure" to look again; why)."""
''')
rep("""            if PAIR and self.n - tr.get("lost", {}).get(k, -10 ** 9) < PAIR_S * 10:
                continue
""", """            if k in skip:
                continue
            if self.by_looks and d_all is not None:
                # another man in this very picture looks plainly more like him: he is that one, not this one
                rival = min((lb.get(k, 9.0) for lb in self.by_looks), default=9.0)
                if rival < BY_OWN_D and rival < d_all - BY_MARGIN:
                    self.by_skipped.append((k, round(float(rival), 3), round(float(d_all), 3)))
                    continue
            if PAIR and self.n - tr.get("lost", {}).get(k, -10 ** 9) < PAIR_S * 10:
                continue
""")
rep("""        person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
        p = person[1] if person is not None else 0.0
        dog = max((d[1] for d in near if d[0] == 1), default=0.0)
""", """        person = max((d for d in near if d[0] == 0), key=lambda d: d[1], default=None)
        p = person[1] if person is not None else 0.0
        dog = max((d[1] for d in near if d[0] == 1), default=0.0)
        self.by_now, self.main_emb = None, None
        if BYSTAND and self.day and aim is not None and self.reid.session is not None and len(dets) > 1:
            try:
                self.by_now = self._by_find(image, dets, person, aim, tr, width, height)
            except Exception:  # noqa: BLE001
                self.by_now = None
""")
rep("""            who, why = self._identity(tr, emb)
""", """            self.by_looks = [b["looks"] for b in self.by_now] if self.by_now else None
            self.by_skipped = []
            who, why = self._identity(tr, emb)
            self.by_looks = None
            self.main_emb = emb
            if self.by_skipped:
                info["by_skip"] = self.by_skipped
""")
rep("""        info["zi"] = len(self.zoom_log)
        self.zoom_log.append(info)
""", """        info["zi"] = len(self.zoom_log)
        self.zoom_log.append(info)
        if self.by_now:
            try:
                self._bystanders(image, person, aim, idx, info, ok, width, height)
            except Exception as exc:  # noqa: BLE001
                info["by_error"] = str(exc)[:200]
        self.by_now = None

    def _by_find(self, image, dets, person, aim, tr, width, height):
        \"\"\"By day: the other men in a close-up, each with his place, his look, and how near that look is to every
        reported man within his reach.\"\"\"
        out = []
        for d in sorted((d for d in dets if d[0] == 0 and d is not person and d[1] >= ZOOM_SCORE), key=lambda d: -d[1]):
            box = tuple(float(v) for v in d[2:])
            if box[3] - box[1] < BY_MIN_H_PX or box[2] - box[0] < 8.0:
                continue
            if any(_ios(box, o) > BY_SAME_IOS for o in ([person[2:]] if person is not None else []) + [b["box"] for b in out]):
                continue
            if any(o[0] != 0 and o[1] >= d[1] and _ios(box, o[2:]) > 0.5 for o in dets):
                continue                                  # the net sees a dog there at least as surely
            xy = self._zoom_place(aim, d, width, height)
            if xy is None or float(np.hypot(*(xy - np.asarray(tr["xy"], dtype=float)))) > BY_RANGE_M:
                continue
            emb = self.reid.embed(image, box)
            if emb is None:
                continue
            looks = {}
            for k, M in enumerate(self.men):
                if M["views"] and self._reach_gap(M, xy) <= GATE_SLACK_M:
                    looks[k] = min(self._d(emb, v) for v in M["views"])
            whole = (box[0] >= BY_EDGE_PX and box[1] >= BY_EDGE_PX and box[2] <= width - BY_EDGE_PX
                     and box[3] <= height - BY_EDGE_PX)
            out.append(dict(det=d, box=box, xy=np.array(xy, dtype=float), emb=emb, looks=looks, whole=whole))
            if len(out) >= BY_MAX:
                break
        return out

    def _bystanders(self, image, person, aim, idx, info, ok, width, height):
        \"\"\"By day: settle the other men in a close-up. A reported man goes to whoever in the picture has the plainly
        better look at him; a whole, surely scored bystander with no reported man left to be is reported on this picture.\"\"\"
        tr = self.tracks[idx]
        strong = {}                      # reported man -> the look distance of the one in this picture who claims him
        if info.get("report") and tr.get("man") is not None:
            strong[tr["man"]] = 0.0      # the man this close-up was aimed at was reported from it just now
            self.report_entry = info
        elif ok and person is not None:
            emb = self.main_emb if self.main_emb is not None else self.reid.embed(image, person[2:])
            if emb is not None:
                for k, M in enumerate(self.men):
                    if M["views"]:
                        dk = min(self._d(emb, v) for v in M["views"])
                        if dk < BY_OWN_D:
                            strong[k] = dk
        for b in sorted(self.by_now, key=lambda b: min(b["looks"].values(), default=9.0)):
            skip = {k for k, dk in strong.items() if dk < b["looks"].get(k, 9.0) - BY_MARGIN}
            for o in self.by_now:
                if o is not b:
                    skip |= {k for k, dk in o["looks"].items() if dk < BY_OWN_D and dk < b["looks"].get(k, 9.0) - BY_MARGIN}
            d = b["det"]
            att = self._outfit(image, b["box"])
            ptr = dict(xy=b["xy"], embs=[b["emb"]], att_now=att, atts=[att] if att is not None else [], apart={},
                       unsure=MAX_UNSURE)
            self.last_p = None
            who, why = self._identity(ptr, b["emb"], skip=skip)
            ps = self.last_p
            inside = self._inside_by(b["xy"])
            e = dict(by=1, main=info.get("zi"), box=[round(float(v), 1) for v in b["box"]], p=round(float(d[1]), 3), cls=0,
                     xy=[round(float(q), 1) for q in b["xy"]], who=who, why=why, p_same=None if ps is None else round(float(ps), 3),
                     cands=self.last_cands, skip=sorted(skip), whole=bool(b["whole"]), track=-1, zooms=0, runner=False,
                     looks={str(k): round(float(v), 3) for k, v in b["looks"].items()}, inside_by=round(float(inside), 1))
            rf = None
            if b["whole"] and self.refiner is not None and self.refiner.session is not None:
                rf = self.refiner.refine(image, b["box"])
                if rf is not None:
                    e["ref"] = [[round(float(v), 1) for v in rf[0]], round(float(rf[1]), 3)]
            if isinstance(who, int):
                if why == "close look" or (ps is not None and ps >= P_HI):
                    self._seen_at(self.men[who], b["xy"], self.n)
                    if b["looks"].get(who, 9.0) < BY_OWN_D:
                        strong[who] = min(strong.get(who, 9.0), b["looks"][who])
            elif (who is None and BY_REPORT and (why in ("first", "out of reach") or (ps is not None and ps < BY_NEW_P))
                    and b["whole"] and d[1] >= BY_P and inside >= REPORT_INSIDE_M
                    and float(np.hypot(*b["xy"])) >= DOCK_EXCLUDE_M
                    and not (PARTIAL and self._partial(d, aim, ptr, d[1]))
                    and self.reports + len(self.report_queue) + (1 if self.report_req is not None else 0) < MAX_REPORTS):
                l, t, r, bb = b["box"]
                if rf is not None and rf[1] < REF_Q:
                    nb = rf[0]
                    l, t = max(0.0, nb[0]), max(0.0, nb[1])
                    r, bb = min(float(width), nb[2]), min(float(height), nb[3])
                    e["refined"] = True
                self.men.append(dict(views=[b["emb"]], deps=[self.last_dep], last_xy=np.array(b["xy"], dtype=float),
                                     last_n=self.n, rep_xy=np.array(b["xy"], dtype=float), rep_n=self.n, runner=False,
                                     hist=[(self.n, np.array(b["xy"], dtype=float))], atts=[att] if att is not None else [],
                                     wrep=self.watch is not None, vsrc=[("rep", len(self.zoom_log))], vtrk=[-1]))
                k = len(self.men) - 1
                strong[k] = 0.0
                self.report_queue.append(((l / width, t / height, r / width, bb / height), e))
                e["report"] = True
                if LINGER and self.watch is None and not self.homing and self.linger_total < LINGER_TOTAL_S * 10:
                    if self.linger is None:
                        self.linger = dict(k=k, n0=self.n, start=self.n)
                    elif self.n - self.linger["start"] < LINGER_MAX_S * 10:
                        self.linger.update(k=k, n0=self.n)
            e["zi"] = len(self.zoom_log)
            self.zoom_log.append(e)
""")
rep("""    def _buttons(self, action, state):
        if self.report_req is not None:
            if self.held[REPORT] > 0.5:
                return
            idx, (l, t, r, b) = self.report_req
""", """    def _buttons(self, action, state):
        if self.report_req is None and self.report_queue:
            box, self.report_entry = self.report_queue.pop(0)     # the next man of the close-up still shown
            self.report_req = (-1, box)
        if self.report_req is not None:
            if self.held[REPORT] > 0.5:
                return
            idx, (l, t, r, b) = self.report_req
""")
rep("""            self.reports += 1
            self.report_info.append(self.zoom_log[-1])
            return
""", """            self.reports += 1
            self.report_info.append(self.report_entry if self.report_entry is not None else self.zoom_log[-1])
            self.report_entry = None
            return
""")
open(dst, "w").write(s)
print("written", dst, len(s.splitlines()), "lines")
