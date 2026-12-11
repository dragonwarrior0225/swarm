"""Why a thief seen inside was never zoomed or never reported (development only): fly an agent on one seed and, on
every main frame, match each visible inside thief to the agent's detections and record what stopped a close-up.

  python diag_zoomgate.py AGENT_PY SEED  ->  one JSON line: per thief, frame counts by outcome
"""
import contextlib, io, json, math, os, sys
import numpy as np
import harness
from harness import _labels, _owners, load_agent
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import sensor_noise


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def main(agent_path, seed):
    agent = load_agent(agent_path)
    M = sys.modules[type(agent).__module__] if type(agent).__module__ in sys.modules else None
    g = type(agent).__init__.__globals__
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=int(seed), sim_dt=SIM_DT))
    ep = env._solar
    agent.reset()
    owners = _owners(ep)
    cur = {}

    class Wrap:
        def __init__(self, net): self.net = net
        def __call__(self, image):
            d = self.net(image); cur["dets"] = d; return d
    agent.detectors = tuple(Wrap(d) for d in agent.detectors)
    orig_zoomable, orig_look = agent._zoomable, agent._look

    def zoomable(tr, xy):
        ok = orig_zoomable(tr, xy)
        reason = "ok"
        if not ok:
            if tr["reported"]: reason = "track reported"
            elif tr.get("zooms", 0) >= g["MAX_ZOOMS_SURE"]: reason = "track zoom cap"
            elif agent.reports >= g["MAX_REPORTS"]: reason = "report cap"
            elif agent.zoom_wait is not None or agent.report_req is not None: reason = "zoom busy"
            elif agent.zooms_left <= 0: reason = "no zooms left"
            elif agent.fence is not None and not bool(g["_inside"](agent.fence, xy[None])[0]) and float(g["_edge_distance"](agent.fence, xy[None])[0]) > g["FENCE_SLACK_M"]:
                reason = "placed outside fence"
            elif float(np.hypot(*xy)) < g["DOCK_EXCLUDE_M"]: reason = "near dock"
            elif tr.get("zooms", 0) >= 2: reason = "rezoom rule"
            else:
                reason = "same man as reported"
        cur.setdefault("z", {})[id(tr)] = reason
        return ok

    def look(observation, state, phase):
        st = np.asarray(state)
        hag = float(st[g["HEIGHT"]]) - agent.terrain.at(np.asarray(st[g["POSITION"]], dtype=float), update=False)
        cur["hag"] = hag; cur["z"] = {}; cur["dets"] = None
        n_log = len(agent.log)
        r = orig_look(observation, state, phase)
        cur["log"] = agent.log[n_log:]
        return r
    orig_buttons = agent._buttons

    def buttons(action):
        cur["req"] = agent.zoom_req
        return orig_buttons(action)
    agent._zoomable, agent._look, agent._buttons = zoomable, look, buttons
    asked = {}          # track index -> thief ident it was asked for

    per = {}
    zooms = {}
    last_view = None
    info = {}
    try:
        for d in range(4000):
            view = sensor_noise.shown_view(ep, "feed")
            labs = None
            if view is not None and view is not last_view:
                last_view = view
                labs = [x for x in _labels(env, ep, view, owners) if x[0] == "thief" and x[6] and (x[4] - x[2]) * (x[5] - x[3]) >= 20]
            cur.clear()
            action = agent.act(obs)
            n_zl = len(agent.zoom_log)
            if labs is not None and cur.get("dets") is None:
                for (k, ident, l, t, r, b, ins) in labs:
                    e = per.setdefault(ident, {})
                    key = "frame not run (%s)" % view.feed
                    e[key] = e.get(key, 0) + 1
            if labs is not None and cur.get("dets") is not None:
                dets = [x for x in cur["dets"] if x[0] == 0]
                req = cur.get("req")
                tracks = agent.tracks
                for (k, ident, l, t, r, b, ins) in labs:
                    e = per.setdefault(ident, {})
                    best = max(((iou(x[2:], (l, t, r, b)), x) for x in dets), default=(0, None), key=lambda p: p[0])
                    if best[1] is None or best[0] < 0.2:
                        key = "not detected"
                    else:
                        sc = best[1][1]
                        ent = [le for le in cur.get("log", []) if abs(le[1] - round(sc, 3)) < 1e-6]
                        if not ent:
                            key = "detected, not placed/kept (%s)" % ("upper frame" if agent.day and (best[1][3] + best[1][5]) / 2 < g["DAY_MIN_V"] * 480 else "other")
                        else:
                            tidx = ent[0][3]
                            tr = tracks[tidx] if tidx < len(tracks) else None
                            if not (g["MIN_REPORT_HAG_M"] <= cur["hag"] <= g["MAX_REPORT_HAG_M"]):
                                key = "height out of range (%.0f m)" % (5 * round(cur["hag"] / 5))
                            elif sc < g["CAND_SCORE"]:
                                key = "score below candidate"
                            else:
                                why = cur["z"].get(id(tr), "not asked")
                                if why == "ok":
                                    key = "zoom asked" if (req is not None and req[0] == tidx) else "lost to a stronger candidate"
                                    if key == "zoom asked":
                                        asked[tidx] = ident
                                else:
                                    key = why
                    e[key] = e.get(key, 0) + 1
            for zl in agent.zoom_log[n_zl:]:
                # the close-up read on this decision: the track it was asked for
                idx = None
                for ti, tr in enumerate(agent.tracks):
                    if [round(float(q), 1) for q in tr["xy"]] == zl["xy"]:
                        idx = ti
                who = asked.get(idx, "other")
                zr = zooms.setdefault(str(who), [])
                zr.append(dict(t=round(ep.time_s, 1), p=zl["p"], dog=zl["dog"], cls=zl["cls"], report=bool(zl.get("report"))))
            obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
            if term or trunc or ep.outcome.end_reason:
                break
        o = ep.outcome
        verdicts = [(round(s * SIM_DT, 1), rep.image, v) for s, rep, v in ep.reports["log"]]
        print(json.dumps(dict(seed=int(seed), night=bool(env._sun.night), threats=o.threats, valid=o.valid_reports,
                              fa=o.false_alarms, verdicts=verdicts, per_thief={str(k): v for k, v in per.items()}, zooms=zooms), default=str), flush=True)
    finally:
        env.close()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
