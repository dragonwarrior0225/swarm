"""collect60 + the true tight boxes of every object in each close-up (labs).
Log a v40-style agent's close-ups with the truth: placement (wide and close-up), identity decision, who it was.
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


# v123 logging: every man's hearing story (as collect99) and the wind-aware re-plan the agent made
from swarm.challenge_families.solar_patrol import theft as T
HEAR = {}
_orig_notice = T._notice
def notice(man, theft, t, distance, reach, airborne, seen):
    was = man.hears
    _orig_notice(man, theft, t, distance, reach, airborne, seen)
    env = G.get("env")
    n = theft.men.index(man)
    rec = HEAR.setdefault(n, {"first_hear": None, "seen_at": None, "reactions": []})
    if man.seen_at is not None and rec["seen_at"] is None:
        rec["seen_at"] = round(man.seen_at, 2)
    if man.hears and not was and rec["first_hear"] is None and env is not None:
        drone = np.asarray(env.pos[0], dtype=float)
        ep = env._solar
        fr = man.actor.at(t)
        rec["first_hear"] = dict(t=round(t, 2), dist=round(float(distance), 1), reach=round(float(reach), 1),
                                 base=round(man.thief.hear_m, 1), seen_before=man.seen_at is not None,
                                 drone=[round(float(drone[0] - ep.dock_position[0]), 1), round(float(drone[1] - ep.dock_position[1]), 1), round(float(drone[2]), 1)],
                                 man=[round(float(fr.x - ep.dock_position[0]), 1), round(float(fr.y - ep.dock_position[1]), 1)],
                                 stage=str(fr.stage)[:16], reaction=man.thief.reaction, bolts=bool(man.thief.bolts_unseen))
    if man.reacting and (not rec["reactions"] or rec["reactions"][-1][1] != man.reacting):
        rec["reactions"].append([round(t, 2), man.reacting])
T._notice = notice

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
        if view is not None:
            info["labs"] = [[l[0], int(l[1]), round(float(l[2]), 1), round(float(l[3]), 1), round(float(l[4]), 1), round(float(l[5]), 1), bool(l[6])]
                            for l in harness._labels(env, ep, view, harness._owners(ep))]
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
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    out = dict(seed=int(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               truth_reports=track.get("reports", []), reads=reads, end=res["end"], landed=res["landed"],
               coverage=res["coverage"], max_h=res["max_h"], act_ms_p99=res["act_ms_p99"], act_ms_max=res["act_ms_max"],
               stages={str(k): v.get("stages", {}) for k, v in track.items() if k != "reports"})
    out["hear"] = {str(k): v for k, v in HEAR.items()}
    out["wroute"] = getattr(agent, "wroute", None)
    out["wroute2"] = getattr(agent, "wroute2", None)
    out["wind"] = [round(float(getattr(agent, "wind_est", 0.0)), 2), int(getattr(agent, "wind_sector", -1)), float(agent._wind_scale())]
    if hasattr(agent, "wind_vec"):
        out["wind_mean"] = [round(float(v), 3) for v in agent.wind_vec / max(1, agent.wind_reads)] + [int(agent.wind_reads)]
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str)
    print(json.dumps({k: out[k] for k in ("seed", "night", "threats", "valid", "fa", "missed", "score", "verdicts", "end", "coverage", "max_h", "act_ms_p99", "act_ms_max")}))

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
