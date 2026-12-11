"""Log a v40-style agent's close-ups with the truth: placement (wide and close-up), identity decision, who it was.
  python dbg/collect40.py AGENT_PY SEED OUT_JSON   (dev only)"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w*h; u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - s
    return s/u if u > 0 else 0.0

def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    reads = []
    base = agent._zoom_back
    def zoom_back(observation, state):
        k, wait = len(agent.zoom_log), agent.zoom_wait
        wide_xy = None if wait is None else np.array(agent.tracks[wait[0]]["xy"], dtype=float)
        base(observation, state)
        if len(agent.zoom_log) <= k or wait is None:
            return
        env = G["env"]; ep = env._solar
        view = sensor_noise.shown_view(ep, "zoom")
        info = dict(agent.zoom_log[-1])
        info.pop("day", None)
        image = observation["zoom"]; H, W = image.shape[:2]
        dets = agent.zoom_net(image)
        near = [d for d in dets if math.hypot((d[2]+d[4])/2-W/2, (d[3]+d[5])/2-H/2) < 0.25*W and d[0] == 0]
        person = max(near, key=lambda d: d[1], default=None)
        who, inside, true_xy = None, None, None
        if person is not None and view is not None:
            labs = harness._labels(env, ep, view, harness._owners(ep))
            m = max(((iou(person[2:], l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
            if m[1] is not None and m[0] >= 0.5:
                if m[1][0] == "thief":
                    who, inside = int(m[1][1]), bool(m[1][6])
                    fr = ep.theft.men[who].actor.at(view.step * SIM_DT)
                    true_xy = [round(float(fr.x - ep.dock_position[0]), 2), round(float(fr.y - ep.dock_position[1]), 2)]
                else:
                    who = m[1][0]
            else:
                who = "none" if m[0] < 0.1 else "badbox"
        info.update(t=round(ep.time_s, 1), wide_xy=None if wide_xy is None else [round(float(v), 2) for v in wide_xy],
                    true=who, inside=inside, true_xy=true_xy,
                    drone=[round(float(v), 1) for v in np.asarray(state[0:2])])
        reads.append(info)
    agent._zoom_back = zoom_back
    base_act = agent._act
    def act(observation):
        k = len(agent.zoom_log)
        action = base_act(observation)
        for info in agent.zoom_log[k:]:
            if not info.get("thermal"):
                continue
            # a report made on the main (thermal) frame: who the box is on
            env = G["env"]; ep = env._solar
            view = sensor_noise.shown_view(ep, "feed")
            labs = harness._labels(env, ep, view, harness._owners(ep)) if view is not None else []
            bx = info["box"]
            m = max(((iou(bx, l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0])
            who, inside, true_xy = None, None, None
            if m[1] is not None and m[0] >= 0.5:
                if m[1][0] == "thief":
                    who, inside = int(m[1][1]), bool(m[1][6])
                    fr = ep.theft.men[who].actor.at(view.step * SIM_DT)
                    true_xy = [round(float(fr.x - ep.dock_position[0]), 2), round(float(fr.y - ep.dock_position[1]), 2)]
                else:
                    who = m[1][0]
            else:
                who = "none" if m[0] < 0.1 else "badbox"
            rec = dict(info); rec.pop("day", None)
            st = np.asarray(observation["state"])
            rec.update(t=round(ep.time_s, 1), wide_xy=rec.get("xy"), true=who, inside=inside, true_xy=true_xy,
                       drone=[round(float(v), 1) for v in st[0:2]])
            reads.append(rec)
        return action
    agent._act = act
    tl, samples, lastv = {}, [], {}
    act1 = agent._act
    def act2(observation):
        env = G.get("env")
        if env is not None and env._solar.theft is not None:
            ep = env._solar; th = ep.theft; t = ep.time_s
            drone = np.asarray(env.pos[0], dtype=float)
            view = sensor_noise.shown_view(ep, "feed")
            labs = []
            if view is not None and view is not lastv.get("v"):
                lastv["v"] = view
                labs = harness._labels(env, ep, view, harness._owners(ep))
            for n, man in enumerate(th.men):
                fr = man.actor.at(ep.step * SIM_DT)
                e = tl.setdefault(n, dict(reaction=man.thief.reaction, bolts=bool(man.thief.bolts_unseen), hear_m=round(float(man.thief.hear_m), 1)))
                if fr.index < 0:
                    if "t_enter" in e and "t_gone" not in e:
                        e["t_gone"] = round(t, 1)
                    continue
                xy = np.array([fr.x, fr.y]); d3 = float(np.linalg.norm(drone - np.array([fr.x, fr.y, drone[2] - 17.0 + 1.6])))
                d2 = float(np.hypot(*(drone[:2] - xy)))
                inside = bool(th.site.holds(fr.x, fr.y))
                if man.entered and "t_enter" not in e:
                    e["t_enter"] = round(t, 1)
                if man.entered and not inside and "t_out" not in e and e.get("t_enter", t) < t - 3:
                    e["t_out"] = round(t, 1)
                if man.hears and "t_hear" not in e:
                    e["t_hear"] = round(t, 1); e["d_hear"] = round(d2, 1)
                if man.reacting and "t_react" not in e:
                    e["t_react"] = round(t, 1); e["react"] = str(man.reacting)
                if man.seen_at is not None and "t_seen" not in e:
                    e["t_seen"] = round(float(man.seen_at), 1); e["d_seen"] = round(d2, 1)
                if int(t * 10) % 10 == 0:
                    samples.append([round(t, 1), n, round(float(fr.x - ep.dock_position[0]), 1), round(float(fr.y - ep.dock_position[1]), 1),
                                    round(d2, 1), int(inside), int(bool(man.hears)), str(man.reacting or ""), str(fr.stage)])
            for kind, ident, l, tt, r, b, ins in labs:
                if kind != "thief":
                    continue
                e = tl.setdefault(int(ident), {})
                fr = th.men[ident].actor.at(view.step * SIM_DT)
                d2 = float(np.hypot(*(np.asarray(view.eye[:2]) - np.array([fr.x, fr.y]))))
                hpx = float(b - tt)
                key = "th" if view.feed == "thermal" else "col"
                for name, ok in (("f_" + key, hpx >= 6), ("f10_" + key, hpx >= 10), ("f20_" + key, hpx >= 20)):
                    if ok and ins and name not in e:
                        e[name] = [round(t, 1), round(d2, 1), round(hpx, 1), bool(th.men[ident].hears), str(th.men[ident].reacting or "")]
        return act1(observation)
    agent._act = act2
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    out = dict(seed=int(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               truth_reports=track.get("reports", []), reads=reads, end=res["end"], landed=res["landed"],
               coverage=res["coverage"], max_h=res["max_h"], act_ms_p99=res["act_ms_p99"], act_ms_max=res["act_ms_max"],
               stages={str(k): v.get("stages", {}) for k, v in track.items() if k != "reports"},
               tl={str(k): v for k, v in tl.items()}, samples=samples,
               hold_s=round(getattr(agent, "hold_total", 0) / 10.0, 1), wind=round(float(getattr(agent, "_wind_scale", lambda: 0)()), 2),
               zooms_left=int(getattr(agent, "zooms_left", -1)))
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str)
    print(json.dumps({k: out[k] for k in ("seed", "night", "threats", "valid", "fa", "missed", "score", "verdicts", "end", "coverage", "max_h", "act_ms_p99", "act_ms_max")}))

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
