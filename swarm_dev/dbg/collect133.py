"""collect132 + tblock: for every thermal-frame track at or over 0.80, the conditions of _thermal_reports that stop
its report (or "REPORTED"), with the thief its box sits on.  collect131 + exceptions swallowed by the agent's act() (errors).  collect130 + every strong thermal person box judged as a report would be (tdets), and the agent's own thermal-frame
reports (treps).  collect123 + a full per-man funnel (dev only):
  - every wide frame the agent reads: each thief's judge box (size, inside), the best detection of the agent's own net
    on it (score, class, IoU), the drone's place and height, the feed;
  - every man's timeline each second: place (dock frame), stage, hears / reacting, 3D distance to the drone;
  - (as collect123) close-up reads with the truth, judged reports, stages, hearing story.
  python dbg/collect132.py AGENT_PY SEED OUT_JSON"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise, coverage
import collect123 as C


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


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    calls = []
    wide, timeline, tdets = [], [], []
    G = C.G
    state = {"last_t": -1.0}
    agent.detectors = tuple(Proxy(d, n, calls) for d, n in zip(agent.detectors, ("thermal", "day")))
    if getattr(agent, "night_colour", None) is not None:
        agent.night_colour = Proxy(agent.night_colour, "ncol", calls)
    errors = []
    tblock, tb_new = [], []
    import types as _types
    _mod = _types.SimpleNamespace(**agent._thermal_reports.__func__.__globals__)
    _base_tr = agent._thermal_reports

    def _tr(frame_tracks, pose, width, height, hag):
        out = _base_tr(frame_tracks, pose, width, height, hag)
        try:
            for i, s_, xy, box in frame_tracks:
                if s_ < 0.80:
                    continue
                tr = agent.tracks[i]
                why = []
                if tr.get("man") is not None: why.append("man %s" % tr.get("man"))
                if tr.get("prone_seen"): why.append("prone_seen")
                if (tr.get("dead") or (_mod.TREP_DOG_BLOCK and tr.get("dogged"))) and not (_mod.TREP_DOG_HITS > 0 and s_ >= _mod.TREP_DOG_SCORE and tr.get("plain_since", 0) >= _mod.TREP_DOG_HITS):
                    why.append("dead/dogged (dead %s dogged %s plain_since %s)" % (int(bool(tr.get("dead"))), int(bool(tr.get("dogged"))), tr.get("plain_since")))
                if tr.get("th_hits", 0) < _mod.TREP_HITS: why.append("th_hits %s" % tr.get("th_hits"))
                if _mod.TREP_AFTER_ZOOM and not (tr.get("zoom_back") or tr.get("th_hits", 0) >= _mod.TREP_WAIT_HITS or tr.get("runner")): why.append("no close-up back yet")
                if agent.zoom_wait is not None and agent.zoom_wait[0] == i and not (_mod.TREP_NOW and tr.get("zoom_back")): why.append("close-up on its way")
                l, tt, r, b = box
                if max(b - tt, r - l) < _mod.TREP_MIN_PX: why.append("small")
                if min(l, tt) < _mod.TREP_EDGE_PX or r > width - _mod.TREP_EDGE_PX or b > height - _mod.TREP_EDGE_PX: why.append("edge")
                rng = float(np.hypot(*(xy - pose.eye[:2])))
                need = next(m for lim, m in _mod.TREP_INSIDE_M if rng < lim)
                ins = float(agent._inside_by(xy))
                if ins < need: why.append("inside by %.1f < %.1f (range %.0f)" % (ins, need, rng))
                if float(np.hypot(*xy)) < _mod.DOCK_EXCLUDE_M: why.append("dock")
                if not (_mod.MIN_REPORT_HAG_M <= hag <= _mod.MAX_REPORT_HAG_M): why.append("height %.1f" % hag)
                if agent.watch is not None: why.append("watching")
                if agent.n < _mod.EARLY_REPORT_N: why.append("early")
                for k_, M in enumerate(agent.men):
                    if agent._reach_gap(M, xy) <= _mod.GATE_SLACK_M: why.append("man %d could be here" % k_)
                rep = any(q["track"] == i for q in out)
                tb_new.append([round(agent.n / 10.0, 1), int(i), round(float(s_), 3), [round(float(xy[0]), 1), round(float(xy[1]), 1)],
                               [round(float(v), 1) for v in box], "REPORTED" if rep else "; ".join(why) if why else "(nothing found)",
                               int(tr.get("th_hits", 0)), int(tr.get("zooms", 0)), round(rng, 1), round(ins, 1)])
        except Exception as e:  # noqa: BLE001 - logging only
            tb_new.append([round(agent.n / 10.0, 1), -1, 0.0, None, None, "log error %r" % (e,), 0, 0, 0, 0])
        return out
    agent._thermal_reports = _tr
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
                if name == "thermal":
                    for row in tb_new:
                        if row[4] is not None:
                            m = max(((C.iou(row[4], l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
                            row += [None if m[1] is None or m[0] < 0.3 else str(m[1][0]), None if m[1] is None or m[0] < 0.3 or m[1][0] != "thief" else int(m[1][1]),
                                    round(float(m[0]), 2), None if m[1] is None or m[1][0] != "thief" else int(bool(m[1][6]))]
                        tblock.append(row)
                    del tb_new[:]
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
    out["tblock"] = tblock + tb_new
    # one entry per report pressed, in press order: the path it came by (thermal frame / close-up) and its close-up's number
    out["rep_paths"] = [["thermal" if x.get("thermal") else "zoom", x.get("zi"), x.get("why"), bool(x.get("extra"))]
                        for x in getattr(agent, "report_info", [])]
    out["treps"] = [x for x in getattr(agent, "zoom_log", []) if x.get("thermal")]
    out["timeline"] = timeline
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
        info.update(t=round(ep.time_s, 1), wide_xy=None if wide_xy is None else [round(float(v), 2) for v in wide_xy],
                    true=who, inside=inside, true_xy=true_xy, drone=[round(float(v), 1) for v in np.asarray(state[0:2])])
        READS.append(info)
    agent._zoom_back = zoom_back


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
