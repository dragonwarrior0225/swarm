"""collect_thlook for both feeds: a PASSIVE record of how each of the agent's tracks looks in the WIDE frame it was found
in - thermal frames at night (tlooks, crops) and colour frames by day (clooks, ccrops: 64 x 64 x 3) - dev only; the
agent flies unchanged, so every verdict must equal the plain run's:
  - tlooks: one row per (thermal frame, track updated in it): [track, t, n, box h, box w, score, kind, who, IoU, inside,
    man the track stood for, ground range m, [l, t, r, b]]; kind/who = the true thing under the box (thief index);
    the crop itself, letterboxed to 64 x 64 as thid_train.py does, goes to OUT[:-5] + ".npz" (crops, same order);
  - each close-up read (reads) also keeps `n`, `tmap` = [track, man, reporter] of every track standing for a man just
    BEFORE the read, and `new_man` = the ledger index a report opened;
  - tracks_end: [track, man, reporter, dead, hits, zooms, runner, last t] of every track when the patrol ended;
  - reopen_log / pair_log of the agent.
For an offline replay of the same-man rule with a thermal look added (thid_train.py).
  python dbg/collect_wlook.py AGENT_PY SEED OUT_JSON"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np, cv2
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise, coverage
import collect123 as C

S_TH, MARGIN_TH, MIN_TH, PER_TRACK = 64, 4, 12, 400


def letterbox(c):
    """As thid_train.letterbox: crop (h x w, uint8) -> 64 x 64, aspect kept, padded with the crop's own border level."""
    h, w = c.shape
    s = S_TH / float(max(h, w))
    nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    r = cv2.resize(c, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    edge = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    out = np.full((S_TH, S_TH), int(np.median(edge)), dtype=np.uint8)
    y0, x0 = (S_TH - nh) // 2, (S_TH - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = r
    return out


class Proxy:
    """Stands in for one of the agent's Detector objects and keeps its last output."""
    def __init__(self, det, name, log):
        self._det, self._name, self._log = det, name, log

    def __call__(self, image):
        out = self._det(image)
        self._log.append((self._name, out))
        return out

    def __getattr__(self, k):
        return getattr(self._det, k)


def letterbox3(c):
    """Colour crop (h x w x 3, uint8) -> 64 x 64 x 3, aspect kept, padded with the crop's own border colour."""
    h, w = c.shape[:2]
    s = S_TH / float(max(h, w))
    nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    r = cv2.resize(c, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    edge = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    out = np.empty((S_TH, S_TH, 3), dtype=np.uint8)
    out[:] = np.median(edge, axis=0).astype(np.uint8)
    y0, x0 = (S_TH - nh) // 2, (S_TH - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = r
    return out


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    calls = []
    wide, timeline, tdets = [], [], []
    tlooks, tcrops, tcount = [], [], {}
    clooks, ccrops, ccount = [], [], {}
    G = C.G
    state = {"last_t": -1.0}
    agent.detectors = tuple(Proxy(d, n, calls) for d, n in zip(agent.detectors, ("thermal", "day")))
    if getattr(agent, "night_colour", None) is not None:
        agent.night_colour = Proxy(agent.night_colour, "ncol", calls)
    errors = []
    inner_act = agent._act

    def _act(observation):
        try:
            return inner_act(observation)
        except Exception:  # noqa: BLE001 - logged, then left to the agent's own handler
            import traceback
            env = G.get("env")
            if len(errors) < 12:
                errors.append([None if env is None else round(float(env._solar.time_s), 1), traceback.format_exc()[-1800:]])
            else:
                errors[-1][0] = "more"
            raise
    agent._act = _act
    base_act = agent.act

    def act(observation):
        k = len(calls)
        action = base_act(observation)
        env = G.get("env")
        if env is None:
            return action
        ep = env._solar
        dock = np.asarray(ep.dock_position, dtype=float)
        drone = np.asarray(env.pos[0], dtype=float)
        if len(calls) > k:
            name, dets = calls[-1]
            view = sensor_noise.shown_view(ep, "feed")
            if view is not None:
                labs = harness._labels(env, ep, view, harness._owners(ep))
                hag = float(coverage.height_above_ground(env, ep, view.eye))
                if name == "day" and len(calls) == k + 1:
                    cimg = np.asarray(observation["rgb"])
                    cimg8 = np.clip(np.round(cimg * 255.0), 0, 255).astype(np.uint8) if cimg.dtype != np.uint8 else cimg
                    CH, CW = cimg8.shape[:2]
                    for ti, tr in enumerate(agent.tracks):
                        if tr.get("last_frame") != agent.frame_id or tr.get("frame") is None:
                            continue
                        bl, bt, br, bb = [float(v) for v in tr["frame"]["box"]]
                        if max(br - bl, bb - bt) < MIN_TH or tr["frame"]["width"] != CW or tr["frame"]["height"] != CH:
                            continue
                        ccount[ti] = ccount.get(ti, 0) + 1
                        if ccount[ti] > PER_TRACK and ccount[ti] % 3:
                            continue
                        a_, b_ = max(0, int(math.floor(bt)) - MARGIN_TH), min(CH, int(math.ceil(bb)) + MARGIN_TH)
                        c_, e_ = max(0, int(math.floor(bl)) - MARGIN_TH), min(CW, int(math.ceil(br)) + MARGIN_TH)
                        cr = cimg8[a_:b_, c_:e_, :3]
                        if cr.size == 0 or min(cr.shape[:2]) < 2:
                            continue
                        m = max(((C.iou((bl, bt, br, bb), l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
                        kind = None if m[1] is None or m[0] < 0.1 else str(m[1][0])
                        clooks.append([ti, round(ep.time_s, 1), int(agent.n), round(bb - bt, 1), round(br - bl, 1), round(float(tr["seen"][0]), 3),
                                       kind, None if kind is None else int(m[1][1]), round(float(m[0]), 2),
                                       None if kind != "thief" else int(bool(m[1][6])), tr.get("man"),
                                       round(float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - (drone[:2] - dock[:2])))), 1),
                                       [round(bl, 1), round(bt, 1), round(br, 1), round(bb, 1)]])
                        ccrops.append(letterbox3(np.ascontiguousarray(cr)))
                if name == "thermal" and len(calls) == k + 1:
                    timg = np.asarray(observation["thermal"])
                    if timg.ndim == 3:
                        timg = timg[:, :, 0]
                    timg8 = np.clip(np.round(timg * 255.0), 0, 255).astype(np.uint8) if timg.dtype != np.uint8 else timg
                    TH, TW = timg8.shape[:2]
                    for ti, tr in enumerate(agent.tracks):
                        if tr.get("last_frame") != agent.frame_id or tr.get("frame") is None:
                            continue
                        bl, bt, br, bb = [float(v) for v in tr["frame"]["box"]]
                        if max(br - bl, bb - bt) < MIN_TH or tr["frame"]["width"] != TW or tr["frame"]["height"] != TH:
                            continue
                        tcount[ti] = tcount.get(ti, 0) + 1
                        if tcount[ti] > PER_TRACK and tcount[ti] % 3:
                            continue
                        a_, b_ = max(0, int(math.floor(bt)) - MARGIN_TH), min(TH, int(math.ceil(bb)) + MARGIN_TH)
                        c_, e_ = max(0, int(math.floor(bl)) - MARGIN_TH), min(TW, int(math.ceil(br)) + MARGIN_TH)
                        cr = timg8[a_:b_, c_:e_]
                        if cr.size == 0 or min(cr.shape) < 2:
                            continue
                        m = max(((C.iou((bl, bt, br, bb), l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
                        kind = None if m[1] is None or m[0] < 0.1 else str(m[1][0])
                        tlooks.append([ti, round(ep.time_s, 1), int(agent.n), round(bb - bt, 1), round(br - bl, 1), round(float(tr["seen"][0]), 3),
                                       kind, None if kind is None else int(m[1][1]), round(float(m[0]), 2),
                                       None if kind != "thief" else int(bool(m[1][6])), tr.get("man"),
                                       round(float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - (drone[:2] - dock[:2])))), 1),
                                       [round(bl, 1), round(bt, 1), round(br, 1), round(bb, 1)]])
                        tcrops.append(letterbox(np.ascontiguousarray(cr)))
                if name == "thermal":
                    for d in dets:
                        if d[0] != 0 or d[1] < 0.6:
                            continue
                        m = max(((C.iou(d[2:], l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
                        kind = None if m[1] is None or m[0] < 0.1 else str(m[1][0])
                        tdets.append([round(ep.time_s, 1), round(float(d[1]), 3), round(float(d[5] - d[3]), 1), round(float(d[4] - d[2]), 1),
                                      kind, round(float(m[0]), 2), None if kind != "thief" else int(m[1][1]),
                                      None if kind != "thief" else int(bool(m[1][6])), round(hag, 1),
                                      [round(float(v), 1) for v in d[2:6]]])
                men = []
                for l in labs:
                    if l[0] != "thief":
                        continue
                    box = l[2:6]
                    best = max(((C.iou(d[2:], box), d) for d in dets), default=(0.0, None), key=lambda z: (z[0] >= 0.3, z[1][1] if z[1] is not None else 0))
                    m = [int(l[1]), round(float(box[2] - box[0]), 1), round(float(box[3] - box[1]), 1), int(bool(l[6])),
                         round(float((box[1] + box[3]) / 2.0), 1)]
                    if best[1] is not None and best[0] >= 0.3:
                        m += [int(best[1][0]), round(float(best[1][1]), 3), round(float(best[0]), 2)]
                    else:
                        m += [-1, 0.0, 0.0]
                    # the agent's own track nearest the man's true place (dock frame), and what it holds about it
                    fr = ep.theft.men[int(l[1])].actor.at(view.step * SIM_DT)
                    txy = np.array([fr.x - dock[0], fr.y - dock[1]], dtype=float)
                    near = min(((float(np.hypot(*(np.asarray(tr["xy"], dtype=float) - txy))), i) for i, tr in enumerate(agent.tracks)
                                if agent.n - tr.get("last_n", -10 ** 9) <= 20), default=(None, None))
                    if near[1] is not None and near[0] < 8.0:
                        tr = agent.tracks[near[1]]
                        m += [near[1], round(near[0], 1), tr.get("man"), int(tr.get("zooms", 0)), int(bool(tr.get("dead"))),
                              int(bool(tr.get("reporter"))), int(tr.get("unsure", 0)), int(tr.get("deferred", 0)),
                              round(float(tr.get("best_person", 0.0)), 2), int(tr.get("hits", tr.get("n", 0)) or 0)]
                    men.append(m)
                if men:
                    wide.append(dict(t=round(ep.time_s, 1), net=name, feed=view.feed, hag=round(hag, 1),
                                     drone=[round(float(drone[0] - dock[0]), 1), round(float(drone[1] - dock[1]), 1), round(float(drone[2]), 1)],
                                     men=men))
        if ep.time_s - state["last_t"] >= 1.0 - 1e-6 and ep.theft is not None:
            state["last_t"] = ep.time_s
            row = [round(ep.time_s, 1), [round(float(drone[0] - dock[0]), 1), round(float(drone[1] - dock[1]), 1), round(float(drone[2]), 1)]]
            for man in ep.theft.men:
                fr = man.actor.at(ep.time_s)
                if fr.index < 0:
                    row.append(None)
                    continue
                g = C.T._ground(env, ep, fr.x, fr.y)
                dist = float(np.linalg.norm(np.array([fr.x, fr.y, g + 1.6]) - drone))
                row.append([round(float(fr.x - dock[0]), 1), round(float(fr.y - dock[1]), 1), str(fr.stage)[:20],
                            int(bool(ep.theft.site.holds(fr.x, fr.y))), int(bool(man.hears)), man.reacting or "",
                            round(dist, 1)])
            timeline.append(row)
        return action

    agent.act = act
    # collect123's own wrappers (close-up reads, thermal-frame reports) go on top
    C_main_patch(agent)
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    out = dict(seed=int(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               truth_reports=track.get("reports", []), reads=READS, end=res["end"], landed=res["landed"],
               coverage=res["coverage"], max_h=res["max_h"], act_ms_p99=res["act_ms_p99"], act_ms_max=res["act_ms_max"],
               stages={str(k): v.get("stages", {}) for k, v in track.items() if k != "reports"})
    out["hear"] = {str(k): v for k, v in C.HEAR.items()}
    out["wide"] = wide
    out["tdets"] = tdets
    out["errors"] = errors
    # one entry per report pressed, in press order: the path it came by (thermal frame / close-up) and its close-up's number
    out["rep_paths"] = [["thermal" if x.get("thermal") else "zoom", x.get("zi"), x.get("why"), bool(x.get("extra"))]
                        for x in getattr(agent, "report_info", [])]
    out["treps"] = [x for x in getattr(agent, "zoom_log", []) if x.get("thermal")]
    out["timeline"] = timeline
    out["tlooks"] = tlooks
    out["tlook_cols"] = ["track", "t", "n", "h", "w", "score", "kind", "who", "iou", "inside", "man", "range_m", "box"]
    out["tracks_end"] = [[i, t.get("man"), int(bool(t.get("reporter"))), int(bool(t.get("dead"))), int(t.get("hits", 0)), int(t.get("zooms", 0)),
                          int(bool(t.get("runner"))), round(t.get("last_n", 0) / 10.0, 1)] for i, t in enumerate(agent.tracks)]
    out["reopen_log"] = getattr(agent, "reopen_log", [])
    out["pair_log"] = getattr(agent, "pair_log", [])
    out["n_men"] = len(getattr(agent, "men", []))
    out["clooks"] = clooks
    np.savez_compressed(out_path[:-5] + ".npz", crops=np.stack(tcrops) if tcrops else np.zeros((0, S_TH, S_TH), np.uint8),
                        ccrops=np.stack(ccrops) if ccrops else np.zeros((0, S_TH, S_TH, 3), np.uint8))
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str, separators=(",", ":"))
    print(json.dumps({k: out[k] for k in ("seed", "night", "threats", "valid", "fa", "missed", "verdicts", "end", "coverage")}))


READS = []


def C_main_patch(agent):
    """collect123.main's close-up logging, without its run (copied so both wrappers share one agent)."""
    import math as _m
    base = agent._zoom_back

    def zoom_back(observation, state):
        k, wait = len(agent.zoom_log), agent.zoom_wait
        wide_xy = None if wait is None else np.array(agent.tracks[wait[0]]["xy"], dtype=float)
        tmap = None if wait is None else [[i, t.get("man"), int(bool(t.get("reporter")))] for i, t in enumerate(agent.tracks)
                                          if t.get("man") is not None]
        men0 = len(agent.men)
        base(observation, state)
        if len(agent.zoom_log) <= k or wait is None:
            return
        env = C.G["env"]; ep = env._solar
        view = sensor_noise.shown_view(ep, "zoom")
        info = dict(agent.zoom_log[-1])
        info.pop("day", None)
        image = observation["zoom"]; H, W = image.shape[:2]
        dets = agent.zoom_net(image)
        near = [d for d in dets if _m.hypot((d[2] + d[4]) / 2 - W / 2, (d[3] + d[5]) / 2 - H / 2) < 0.25 * W and d[0] == 0]
        person = max(near, key=lambda d: d[1], default=None)
        who, inside, true_xy = None, None, None
        labs = harness._labels(env, ep, view, harness._owners(ep)) if view is not None else []
        if person is not None and view is not None:
            m = max(((C.iou(person[2:], l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
            if m[1] is not None and m[0] >= 0.5:
                if m[1][0] == "thief":
                    who, inside = int(m[1][1]), bool(m[1][6])
                    fr = ep.theft.men[who].actor.at(view.step * SIM_DT)
                    true_xy = [round(float(fr.x - ep.dock_position[0]), 2), round(float(fr.y - ep.dock_position[1]), 2)]
                else:
                    who = m[1][0]
            else:
                who = "none" if m[0] < 0.1 else "badbox"
        info["labs"] = [[l[0], int(l[1]), round(float(l[2]), 1), round(float(l[3]), 1), round(float(l[4]), 1), round(float(l[5]), 1), bool(l[6])]
                        for l in labs]
        info.update(n=int(agent.n), tmap=tmap, new_man=(len(agent.men) - 1 if len(agent.men) > men0 else None))
        info.update(t=round(ep.time_s, 1), wide_xy=None if wide_xy is None else [round(float(v), 2) for v in wide_xy],
                    true=who, inside=inside, true_xy=true_xy, drone=[round(float(v), 1) for v in np.asarray(state[0:2])])
        READS.append(info)
    agent._zoom_back = zoom_back


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
