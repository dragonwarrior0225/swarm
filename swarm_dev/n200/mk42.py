"""v264 = v262 + FAR EDGE rule for day reports.
From 30-50 m the agent places a man 2 m off in 10-20 % of close-ups and 3 m off in 5-13 % (under 20 m: 2 % and 0.5 %).
With the fence watch the drone stands 35-50 m from the hole and looks at it for seconds: crew mates still waiting
OUTSIDE were placed inside and reported (v262 dev screen, 146 watch flights: 5 "not_threat" reports, and each of
those men, now on the ledger, was then held as himself when he did come in: 10 mistakes against 5 fence misses fixed).
Now, by day: the depth inside the fence a report needs grows with the range it is seen from (1 m up to 20 m, then
+0.15 m per metre); from 28 m on, a man placed less than 10 m inside also needs an earlier look (0.8-8 s before)
that placed him inside; and no bystander is reported from that far that near the fence. Only within 90 s and 20 m
of a fence watch: without a watch the patrol flies exactly as before.
python3 n200/mk42.py SRC_PY DST_PY"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (old[:70], s.count(old))
    s = s.replace(old, new)


rep("""MAX_REPORT_HAG_M = 21.5
""", """MAX_REPORT_HAG_M = 21.5
FAR_EDGE = _flag("SP_FAR_EDGE", "1")                            # by day: from afar a man near the fence line is placed too loosely
FE_R0, FE_K = float(os.environ.get("SP_FE_R0", 20.0)), float(os.environ.get("SP_FE_K", 0.15))   # depth asked: +K m per metre of range over R0
FE_RANGE_M = float(os.environ.get("SP_FE_RANGE", 28.0))         # from this far ...
FE_DEEP_M = float(os.environ.get("SP_FE_DEEP", 10.0))           # ... a man placed less deep than this needs an earlier look placing him inside
FE_PREV_IN_M = 1.0
FE_AFTER_S, FE_NEAR_M = float(os.environ.get("SP_FE_AFTER", 90.0)), float(os.environ.get("SP_FE_NEAR", 20.0))   # only this long after a watch began, this near its hole
""")
rep("""    def _zoomable(self, tr):
""", """    def _fe_on(self, xy):
        \"\"\"Whether the far edge rule holds for a man placed here: a fence watch began near by not long ago (elsewhere
        the patrol reports nobody from afar at the fence line, and stays as it was).\"\"\"
        if not (FAR_EDGE and self.day and self.watch_log):
            return False
        t0, spot = self.watch_log[-1][0], self.watch_log[-1][1]     # (the watch's end time is appended later)
        return self.n / 10.0 - t0 <= FE_AFTER_S and float(np.hypot(*(np.asarray(xy, dtype=float) - np.asarray(spot, dtype=float)))) <= FE_NEAR_M

    def _zoomable(self, tr):
""")
rep("""            runner = RUNNERS and tr.get("runner")
            inside = self._inside_by(tr["xy"])
            if who == "pending":
""", """            runner = RUNNERS and tr.get("runner")
            inside = self._inside_by(tr["xy"])
            need_in = (WATCH_INSIDE_M if (self._watched(tr) and tr.get("deferred", 0) < 3)
                       else REPORT_INSIDE_M if self._watched(tr) else RUNNER_INSIDE_M if runner else REPORT_INSIDE_M)
            if aim is not None and not runner and self._fe_on(tr["xy"]):
                far_m = float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - np.asarray(aim[0][:2]))))
                before = tr.get("fe_prev")
                tr["fe_prev"] = (self.n, float(inside))
                info["far_m"], info["in_by"] = round(far_m, 1), round(float(inside), 1)
                if far_m > FE_R0:
                    need_in = max(need_in, REPORT_INSIDE_M + FE_K * (far_m - FE_R0))
                    if (far_m >= FE_RANGE_M and need_in <= inside < FE_DEEP_M and who is None
                            and not (before is not None and 8 <= self.n - before[0] <= 80 and before[1] >= FE_PREV_IN_M)):
                        need_in = inside + 1.0            # one look from afar is not enough at the fence line
                        info["fe_wait"] = True
            if who == "pending":
""")
rep("""            elif inside < (WATCH_INSIDE_M if (self._watched(tr) and tr.get("deferred", 0) < 3)
                           else REPORT_INSIDE_M if self._watched(tr) else RUNNER_INSIDE_M if runner else REPORT_INSIDE_M):
""", """            elif inside < need_in:
""")
rep("""            inside = self._inside_by(b["xy"])
            e = dict(by=1, main=info.get("zi"),""", """            inside = self._inside_by(b["xy"])
            by_need = REPORT_INSIDE_M
            if aim is not None and self._fe_on(b["xy"]):
                far_b = float(np.hypot(*(np.asarray(b["xy"], dtype=float) - np.asarray(aim[0][:2]))))
                if far_b > FE_R0:
                    by_need = REPORT_INSIDE_M + FE_K * (far_b - FE_R0)
                if far_b >= FE_RANGE_M and inside < FE_DEEP_M:
                    by_need = 1e9                         # at the fence line from afar: he gets looks of his own
            e = dict(by=1, main=info.get("zi"),""")
rep("""                    and b["whole"] and d[1] >= BY_P and inside >= REPORT_INSIDE_M
""", """                    and b["whole"] and d[1] >= BY_P and inside >= by_need
""")
rep("""        except Exception:  # noqa: BLE001 - never crash a patrol: keep flying as before, press nothing new
            action = self.held.copy() if self.held is not None else np.zeros(ACTION_DIM, dtype=np.float32)
""", """        except Exception as exc:  # noqa: BLE001 - never crash a patrol: keep flying as before, press nothing new
            self.act_errors = getattr(self, "act_errors", 0) + 1        # counted, for the flight log
            self.act_error = repr(exc)[:200]
            action = self.held.copy() if self.held is not None else np.zeros(ACTION_DIM, dtype=np.float32)
""")
s = s.replace('"""Swarm Sentinel agent v262 (v260 + by day a short fence watch: 18 s a watch, 45 s a patrol, watch-crew rule)',
              '"""Swarm Sentinel agent v264 (v260 + by day a short fence watch: 18 s a watch, 45 s a patrol, watch-crew rule; + far edge rule: depth inside the fence a report needs grows with range)', 1)
open(dst, "w").write(s)
