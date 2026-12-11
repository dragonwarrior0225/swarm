"""Development harness: fly a Sentinel agent in-process and read the simulator's ground truth.

Not part of the submission. It flies the same environment the benchmark builds, hands the agent the same
observation dict, and afterwards reads the episode's outcome, score and report verdicts. With record=True it also
keeps every main-camera and zoom frame the agent was shown, with the tight boxes of every thief and decoy in it.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.environ.get("SWARM_ROOT", "/root/swarm"))
os.environ.setdefault("OMP_NUM_THREADS", "1")

from swarm.constants import SIM_DT  # noqa: E402
from swarm.utils.env_factory import make_env_with_initial_obs  # noqa: E402
from swarm.challenge_families.solar_patrol.task import solar_patrol_task  # noqa: E402
from swarm.challenge_families.solar_patrol import theft, decoys, reports, sensor_noise, camera, coverage, score  # noqa: E402


NEG_KEEP = float(os.environ.get('NEG_KEEP', 1.0))


def load_agent(path: str):
    spec = importlib.util.spec_from_file_location("drone_agent_dev", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.DroneFlightController()


def _owners(ep):
    # 6.1 judges a report on the man's body only (not the bolt cutters he holds)
    bodies = getattr(theft, "person_bodies", theft.bodies)
    owners = {uid: ("thief", t) for uid, t in bodies(ep).items()}
    for uid, kind in decoys.bodies(ep).items():
        owners[uid] = (kind, uid)
    return owners


def _labels(env, ep, view, owners):
    out = []
    if view is None or view.objects is None:
        return out
    boxes = reports.object_boxes(view, owners)
    for key, (l, t, r, b) in boxes.items():
        kind, ident = key
        inside = bool(theft.inside(ep, ident, view.step)) if kind == "thief" else False
        out.append((kind, int(ident), l, t, r, b, inside))
    return out


def run(agent_path: str, seed: int, record: bool = False, out_dir: str | None = None, max_decisions: int = 4000,
        agent=None, trace=None, track=None):
    with contextlib.redirect_stdout(io.StringIO()):
        env, obs = make_env_with_initial_obs(solar_patrol_task(seed=int(seed), sim_dt=SIM_DT))
    ep = env._solar
    agent = agent or load_agent(agent_path)
    agent.reset()
    owners = _owners(ep)
    frames, last = [], {"feed": None, "zoom": None}
    t0 = time.time()
    act_s = []
    info = {}
    try:
        for d in range(max_decisions):
            if record:
                for image in ("feed", "zoom"):
                    view = sensor_noise.shown_view(ep, image)
                    if view is not None and view is not last[image]:
                        last[image] = view
                        labs = _labels(env, ep, view, owners)
                        if image == "feed" and not any(l[0] in ("thief", "dog", "truck") for l in labs) and np.random.random() > NEG_KEEP:
                            continue
                        if image == "feed":
                            img = obs["thermal"] if view.feed == "thermal" else obs["rgb"]
                        else:
                            img = obs["zoom"]
                        h = coverage.height_above_ground(env, ep, view.eye)
                        frames.append(dict(decision=d, image=image, feed=view.feed, step=view.step,
                                           img=(np.asarray(img) * 255).round().astype(np.uint8),
                                           labels=labs, hag=h, night=bool(env._sun.night),
                                           state=np.asarray(obs["state"]).copy()))
            if track is not None:
                for image in ("feed", "zoom"):
                    view = sensor_noise.shown_view(ep, image)
                    if view is not None and view is not last.get("t" + image):
                        last["t" + image] = view
                        for kind, ident, l, t, r, b, inside in _labels(env, ep, view, owners):
                            if kind != "thief":
                                continue
                            e = track.setdefault(ident, dict(feed=0, feed_in=0, feed_hmax=0.0, zoom=0, zoom_in=0, zoom_hmax=0.0))
                            e[image] += 1
                            e[image + "_in"] += int(inside)
                            e[image + "_hmax"] = max(e[image + "_hmax"], float(b - t))
            if track is not None and d % 10 == 0:
                for n, person in enumerate(theft.people(ep)):
                    pass
                if ep.theft is not None:
                    for n, man in enumerate(ep.theft.men):
                        fr = man.actor.at(ep.step * SIM_DT)
                        stg = "gone" if fr.index < 0 or fr.stage is None and False else str(fr.stage)
                        e = track.setdefault(n, dict(feed=0, feed_in=0, feed_hmax=0.0, zoom=0, zoom_in=0, zoom_hmax=0.0))
                        sc = e.setdefault("stages", {})
                        key = ("out:" if not ep.theft.site.holds(fr.x, fr.y) else "") + stg.split(":")[0] + (":" + stg.split(":")[1].strip() if ":" in stg else "")
                        sc[key] = sc.get(key, 0) + 1
            a0 = time.perf_counter()
            action = agent.act(obs)
            act_s.append(time.perf_counter() - a0)
            n_log = len(ep.reports["log"]) if track is not None else 0
            obs, _r, terminated, truncated, info = env.step(np.asarray(action, dtype=np.float32)[None, :])
            if track is not None and len(ep.reports["log"]) > n_log:
                for _s, rep, verdict in ep.reports["log"][n_log:]:
                    view = sensor_noise.shown_view(ep, rep.image)
                    hit = None
                    if view is not None and view.objects is not None:
                        m = reports.best_match(view, rep.box, reports.object_boxes(view, owners))
                        hit = m
                    who = None
                    if hit is not None and hit[0] == "thief":
                        fr = ep.theft.men[hit[1]].actor.at(ep.step * SIM_DT)
                        who = dict(thief=int(hit[1]), xy=[round(float(fr.x - ep.dock_position[0]), 1), round(float(fr.y - ep.dock_position[1]), 1)])
                    pos = np.asarray(env.pos[0][:2]) - ep.dock_position[:2]
                    track.setdefault("reports", []).append(dict(t=round(ep.time_s, 1), verdict=verdict, hit=str(hit), who=who,
                                                                drone=[round(float(v), 1) for v in pos]))
            if trace is not None and d % 5 == 0:
                st = np.asarray(obs["state"])
                pos = env._getDroneStateVector(0)[0:3] if hasattr(env, "_getDroneStateVector") else None
                trace.append((round(ep.time_s, 1), int(st[23]), round(float(coverage.height_above_ground(env, ep, tuple(pos))), 2) if pos is not None else None,
                              round(float(st[7]), 2), [round(float(v), 1) for v in st[0:2]]))
            if terminated or truncated or ep.outcome.end_reason:
                break
        o = ep.outcome
        sc = ep.score or {}
        result = dict(seed=int(seed), night=bool(env._sun.night), end=o.end_reason, threats=o.threats,
                      valid=o.valid_reports, false_alarms=o.false_alarms, missed=o.missed_threats,
                      coverage=round(o.coverage, 4), landed=o.landed_in_dock, max_h=round(o.max_height_m, 2),
                      min_threat_m=o.min_threat_distance_m, zooms=o.zooms_used, time_s=round(ep.time_s, 1),
                      verdicts=[(s, rep.image, rep.kind, v) for s, rep, v in ep.reports["log"]],
                      wall_s=round(time.time() - t0, 1), act_ms_p99=round(1000 * float(np.percentile(act_s, 99)), 1),
                      act_ms_max=round(1000 * max(act_s), 1))
        metrics = {k: getattr(o, k) for k in o.__dataclass_fields__}
        result["score"] = round(score.score(None, metrics)["final_score"], 4)
    finally:
        env.close()
    if record and out_dir:
        os.makedirs(out_dir, exist_ok=True)
        import gzip, pickle
        with gzip.open(os.path.join(out_dir, f"seed_{seed}.pkl.gz"), "wb", compresslevel=3) as fh:
            pickle.dump(dict(result=result, frames=frames), fh)
    return result


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser()
    ap.add_argument("agent")
    ap.add_argument("seeds", nargs="+", type=int)
    ap.add_argument("--record", default=None)
    a = ap.parse_args()
    for s in a.seeds:
        print(json.dumps(run(a.agent, s, record=bool(a.record), out_dir=a.record), default=str), flush=True)
