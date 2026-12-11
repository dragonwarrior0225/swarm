"""v254 = v253 + by day: (1) a wider claim rule inside one close-up: a man in the picture keeps a reported man against
another in it by BY_MARGIN when his look is near (< BY_OWN_D), by BY_MARGIN2 when it is only plausible (< BY_RIVAL_MAX);
a man the aimed person was put down as counts as claimed with that look; (2) a track labelled as a reported man whose
close-up shows that man standing elsewhere in the picture loses the label and is decided afresh (2026-12-09: 67 close-ups
of unreported men were filed under a mate's track on 483 crew flights, 15 of those men never reported); (3) the gallery
door: an extra look joins a man's looks only within GATHER_KEEP_DAY and when no other reported man is nearer to it
(51 of 3643 extra looks belonged to another man).      python3 n200/mk38.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


rep("BY_MIN_H_PX, BY_EDGE_PX, BY_SAME_IOS, BY_RANGE_M, BY_MAX = 30.0, 6.0, 0.3, 25.0, 3\n",
    """BY_MIN_H_PX, BY_EDGE_PX, BY_SAME_IOS, BY_RANGE_M, BY_MAX = 30.0, 6.0, 0.3, 25.0, 3
BY_MARGIN2 = float(os.environ.get("SP_BY_MARGIN2", 0.3))         # ... or by this much when the claim is only plausible
BY_RIVAL_MAX = float(os.environ.get("SP_BY_RIVAL", 0.8))         # ... (a look under this)
BY_UNLABEL = _flag("SP_BY_UNLABEL", "1")                         # a labelled track showing someone else is decided afresh
GATHER_KEEP_DAY = float(os.environ.get("SP_GKEEP_DAY", 0.5))     # by day an extra look joins his only this near his others
GATHER_OWN = _flag("SP_GOWN", "1")                               # ... and nearer to his than to any other reported man's


def _beats(rival, mine):
    \"\"\"Whether another's look at a reported man (rival) plainly beats this one's (mine) inside one picture.\"\"\"
    return rival < BY_RIVAL_MAX and rival < mine - (BY_MARGIN if rival < BY_OWN_D else BY_MARGIN2)
""")
rep("""                rival = min((lb.get(k, 9.0) for lb in self.by_looks), default=9.0)
                if rival < BY_OWN_D and rival < d_all - BY_MARGIN:
""", """                rival = min((lb.get(k, 9.0) for lb in self.by_looks), default=9.0)
                if _beats(rival, d_all):
""")
# (2) a labelled track whose man stands elsewhere in the picture
rep("""        if ok and tr.get("man") is not None and GATHER and gathering:
            M = self.men[tr["man"]]
""", """        if BYSTAND and BY_UNLABEL and self.day and ok and tr.get("man") is not None and self.by_now and self.reid.session is not None:
            emb0 = self.reid.embed(image, person[2:])
            M0 = self.men[tr["man"]]
            if emb0 is not None and M0["views"]:
                d0 = min(self._d(emb0, v) for v in M0["views"])
                rival = min((b["looks"].get(tr["man"], 9.0) for b in self.by_now), default=9.0)
                if _beats(rival, d0):
                    info["by_unlabel"] = [tr["man"], round(float(d0), 3), round(float(rival), 3)]
                    tr["man"], tr["reporter"], tr["unsure"] = None, False, 0
                    for key in ("looks", "embs", "atts", "att_now"):
                        tr.pop(key, None)
                    gathering = False
        if ok and tr.get("man") is not None and GATHER and gathering:
            info["gman"] = tr["man"]
            M = self.men[tr["man"]]
""")
rep("""                if (d < GATHER_KEEP and len(M["views"]) < MAX_VIEWS and (tr.get("reporter") or not GATHER_TRUST)
                        and float(np.hypot(*(np.asarray(tr["xy"]) - M["last_xy"]))) < GATHER_NEAR_M):
                    M["views"].append(emb)
""", """                other = 9.0
                if GATHER_OWN and self.day:
                    other = min((min(self._d(emb, v) for v in M2["views"]) for k2, M2 in enumerate(self.men)
                                 if k2 != tr["man"] and M2["views"]), default=9.0)
                    info["gather_o"] = round(float(other), 3)
                if (d < (GATHER_KEEP_DAY if self.day else GATHER_KEEP) and (other >= d or not (GATHER_OWN and self.day))
                        and len(M["views"]) < MAX_VIEWS and (tr.get("reporter") or not GATHER_TRUST)
                        and float(np.hypot(*(np.asarray(tr["xy"]) - M["last_xy"]))) < GATHER_NEAR_M):
                    info["gadd"] = True
                    M["views"].append(emb)
""")
# (1) claims inside the picture
rep("""            if emb is not None:
                for k, M in enumerate(self.men):
                    if M["views"]:
                        dk = min(self._d(emb, v) for v in M["views"])
                        if dk < BY_OWN_D:
                            strong[k] = dk
""", """            held = info.get("who") if isinstance(info.get("who"), int) else info.get("gman")
            if emb is not None:
                for k, M in enumerate(self.men):
                    if M["views"]:
                        dk = min(self._d(emb, v) for v in M["views"])
                        if dk < BY_OWN_D or k == held:
                            strong[k] = dk
""")
rep("""            skip = {k for k, dk in strong.items() if dk < b["looks"].get(k, 9.0) - BY_MARGIN}
            for o in self.by_now:
                if o is not b:
                    skip |= {k for k, dk in o["looks"].items() if dk < BY_OWN_D and dk < b["looks"].get(k, 9.0) - BY_MARGIN}
""", """            skip = {k for k, dk in strong.items() if dk == 0.0 or _beats(dk, b["looks"].get(k, 9.0))}
            for o in self.by_now:
                if o is not b:
                    skip |= {k for k, dk in o["looks"].items() if _beats(dk, b["looks"].get(k, 9.0))}
""")
# (4) trusted looks: a plain match and a new gallery look both need the man's own trusted looks (his report look and his
# reporting track's) to be near, not only a look added later from a held track (2026-12-09, 483 crew flights: plain
# matches with the trusted look < 0.25 were wrong 1.6 %, with it >= 0.4 wrong 18 %)
rep("GATHER_OWN = _flag(\"SP_GOWN\", \"1\")", """CLOSE_TRUST_D = float(os.environ.get("SP_CLOSE_TRUST", 0.4))      # by day a plain match needs a trusted look this near
GATHER_OWN = _flag("SP_GOWN", "1")""")
rep("""    def _seen_at(self, M, xy, n):
""", """    def _d_trusted(self, emb, M):
        \"\"\"The look distance to a man's trusted looks only: his report look and those his reporting track added.\"\"\"
        vs = M.get("vsrc", [])
        if len(vs) == len(M["views"]):
            t = [self._d(emb, v) for v, sv in zip(M["views"], vs) if sv[0] in ("rep", "gr")]
            if t:
                return min(t)
        return self._d(emb, M["views"][0]) if M["views"] else 9.0

    def _seen_at(self, M, xy, n):
""")
rep("""            if d_all < CLOSE_LOOK_D or (gated and GATE_CLOSE_SURE):
""", """            if ((d_all < CLOSE_LOOK_D and (self.day is not True or self._d_trusted(emb, M) < CLOSE_TRUST_D))
                    or (gated and GATE_CLOSE_SURE)):
""")
rep("""                    if HOLD_VIEWS and d < REID_KEEP and len(M["views"]) < MAX_VIEWS:
""", """                    if (HOLD_VIEWS and d < REID_KEEP and len(M["views"]) < MAX_VIEWS
                            and (self.day is not True or self._d_trusted(emb, M) < GATHER_KEEP_DAY)):
""")
rep("""                if (d < (GATHER_KEEP_DAY if self.day else GATHER_KEEP) and (other >= d or not (GATHER_OWN and self.day))
""", """                if ((self._d_trusted(emb, M) < GATHER_KEEP_DAY if self.day else d < GATHER_KEEP)
                        and (other >= d or not (GATHER_OWN and self.day))
""")
# (6) time: a bystander's garments and refined box are read only when he is reported (the garment net is the costliest
# call: under full machine load 115 ms against 32 ms for a look and 28 ms for the refiner)
rep("""            att = self._outfit(image, b["box"])
            ptr = dict(xy=b["xy"], embs=[b["emb"]], att_now=att, atts=[att] if att is not None else [], apart={},
                       unsure=MAX_UNSURE)
""", """            att = None
            ptr = dict(xy=b["xy"], embs=[b["emb"]], att_now=None, atts=[], apart={}, unsure=MAX_UNSURE)
""")
rep("""            rf = None
            if b["whole"] and self.refiner is not None and self.refiner.session is not None:
                rf = self.refiner.refine(image, b["box"])
                if rf is not None:
                    e["ref"] = [[round(float(v), 1) for v in rf[0]], round(float(rf[1]), 3)]
""", """            rf = None
""")
rep("""                l, t, r, bb = b["box"]
                if rf is not None and rf[1] < REF_Q:
""", """                if self.refiner is not None and self.refiner.session is not None:
                    rf = self.refiner.refine(image, b["box"])
                    if rf is not None:
                        e["ref"] = [[round(float(v), 1) for v in rf[0]], round(float(rf[1]), 3)]
                att = self._outfit(image, b["box"])
                l, t, r, bb = b["box"]
                if rf is not None and rf[1] < REF_Q:
""")
# (5) bystander reports from score 0.7: on 41 whole bystanders with a refiner reading every refined box at score >= 0.7
# sat on the man (32 of 32); under 0.7 it was 7 of 9
rep('BY_P = float(os.environ.get("SP_BY_P", 0.85))', 'BY_P = float(os.environ.get("SP_BY_P", 0.7))')
open(dst, "w").write(s)
print("written", dst, len(s.splitlines()), "lines")
