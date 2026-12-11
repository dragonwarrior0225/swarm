"""Why a thief the wide detector saw inside was never zoomed, for v12-style agents (development only).

Per thief and per main frame that shows him inside the fence: no detection, below the candidate score, upper frame
(day), report height out of range, or the _zoomable gate that said no (reported, zoom cap, re-zoom wait, busy,
outside fence, dock, repeat gate), or 'outbid' when he passed every gate but another candidate took the zoom.

usage: SWARM_ROOT=/root/swarm61 python trace_gate12.py SEED [AGENT]
"""
import collections
import contextlib
import inspect
import io
import sys

import numpy as np

import harness
from harness import SIM_DT, _labels, _owners, make_env_with_initial_obs, sensor_noise, solar_patrol_task

seed = int(sys.argv[1])
agent_path = sys.argv[2] if len(sys.argv) > 2 else "v12/drone_agent.py"
agent = harness.load_agent(agent_path)
mod = inspect.getmodule(type(agent)) or __import__("types").SimpleNamespace(**type(agent).act.__globals__)


def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h
    return s / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s + 1e-9)


cur = {"dets": None}


class Wrap:
    def __init__(self, d):
        self.d = d

    def __call__(self, img):
        out = self.d(img)
        cur["dets"] = out
        return out


def reason(tr, xy):
    if tr["reported"]:
        return "reported"
    if tr.get("zooms", 0) >= mod.MAX_ZOOMS_SURE:
        return "track_zoom_cap"
    if agent.reports >= mod.MAX_REPORTS:
        return "max_reports"
    if agent.zoom_wait is not None:
        return "zoom_wait"
    if agent.report_req is not None:
        return "report_req"
    if agent.zooms_left <= 0:
        return "no_zooms"
    if agent.fence is not None:
        inside = bool(mod._inside(agent.fence, xy[None])[0])
        if not inside and float(mod._edge_distance(agent.fence, xy[None])[0]) > mod.FENCE_SLACK_M:
            return "outside_fence"
    if float(np.hypot(*xy)) < mod.DOCK_EXCLUDE_M:
        return "dock"
    if tr.get("zooms", 0) >= 2 and (tr.get("best_person", 0.0) < mod.REZOOM_SCORE
                                    or agent.n - tr.get("zoom_n", -999) < mod.REZOOM_DECISIONS):
        return "rezoom_rule"
    if agent._same_man(tr, xy):
        return "repeat_gate"
    return "ok"


calls = []
orig_z = agent._zoomable


def z(tr, xy):
    calls.append((tr, np.array(xy, dtype=float), reason(tr, xy)))
    return orig_z(tr, xy)


with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
agent.reset()
agent.detectors = tuple(Wrap(d) for d in agent.detectors)
agent._zoomable = z
owners = _owners(ep)
stats = collections.defaultdict(collections.Counter)
first_ok = {}
last = None
for _d in range(4000):
    view = sensor_noise.shown_view(ep, "feed")
    newv = view is not None and view is not last
    labs = [l for l in _labels(env, ep, view, owners) if l[0] == "thief" and l[6]] if newv else []
    last = view
    cur["dets"] = None
    calls.clear()
    zoom_req_before = agent.zoom_req
    action = agent.act(obs)
    if labs and cur["dets"] is not None:
        state = np.asarray(obs["state"], dtype=float)
        img = obs["rgb"] if agent.day else obs["thermal"]
        H, W = img.shape[:2]
        vfov = mod.COLOUR_VFOV_DEG if agent.day else mod.THERMAL_VFOV_DEG
        zoomed_now = action[mod.ZOOM] > 0.5
        for l in labs:
            S = stats[l[1]]
            S["frames"] += 1
            m = [x for x in cur["dets"] if x[0] == 0 and iou(x[2:6], l[2:6]) > 0.3]
            if not m:
                S["no_det"] += 1
                continue
            b = max(m, key=lambda x: x[1])
            if b[1] < mod.CAND_SCORE:
                S["below_cand"] += 1
                continue
            if agent.day and (b[3] + b[5]) / 2 < mod.DAY_MIN_V * H:
                S["upper_frame"] += 1
                continue
            gp = mod.ground_point(state, (b[2] + b[4]) / 2, (b[3] + b[5]) / 2, W, H, vfov, agent.terrain)
            if gp is None:
                S["ground_none"] += 1
                continue
            near = [c for c in calls if float(np.hypot(*(c[1] - gp))) < 0.5]
            if not near:
                hag = float(state[mod.HEIGHT]) - agent.terrain.at(state[mod.POSITION], update=False)
                S["hag_low" if hag < mod.MIN_REPORT_HAG_M else ("hag_high" if hag > mod.MAX_REPORT_HAG_M else "no_call")] += 1
                continue
            r = near[0][2]
            if r == "ok":
                cx = (b[2] + b[4]) / 2 / W
                if zoomed_now and abs(float(action[mod.ZOOM_BOX.start]) - cx) < 0.02:
                    r = "zoomed"
                else:
                    r = "outbid_or_wait"
            S[r] += 1
            if r == "repeat_gate":
                S.setdefault("_rg", [])
                rep = [o for o in agent.tracks if o is not near[0][0] and o["reported"]]
                if rep:
                    o = min(rep, key=lambda o: float(np.hypot(*(o["xy"] - gp))))
                    S["_rg"].append((round(ep.time_s), round(float(np.hypot(*(o["xy"] - gp))), 1)))
    obs, _r, term, trunc, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
    if term or trunc or ep.outcome.end_reason:
        break
print(seed, "day" if agent.day else "night", "valid", ep.outcome.valid_reports, "/", ep.outcome.threats, flush=True)
for k, S in sorted(stats.items()):
    rg = S.pop("_rg", None)
    print("  thief", k, dict(S), ("repeat-gate (t, m to reported): " + str(rg[:12])) if rg else "")
env.close()
