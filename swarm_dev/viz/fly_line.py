"""Fly a legacy-patrol agent (v100) once and log what the moving-line pictures need (dev only), on any night, empty too:
  - poses: every 0.5 s the drone's place (dock frame), its height over the ground, what the agent is doing (close-up
    pending, watching, homing) and the view of the frame it was last shown on the main feed and on the zoom feed
    (which camera, from where, looking where);
  - (as collect130) every man's place each second, the close-up reads with the truth, judged reports, the hearing story.
  /root/swarm/miner_env/bin/python viz/fly_line.py AGENT_PY SEED OUT_JSON"""
import json, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise, coverage
import collect123 as C
import collect130 as C130


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    poses, timeline = [], []
    G = C.G
    st = {"pose_t": -1.0, "last_t": -1.0}
    base_act = agent.act

    def act(observation):
        action = base_act(observation)
        env = G.get("env")
        if env is None:
            return action
        ep = env._solar
        dock = np.asarray(ep.dock_position, dtype=float)
        drone = np.asarray(env.pos[0], dtype=float)
        t = float(ep.time_s)
        if t - st["pose_t"] >= 0.5 - 1e-6:
            st["pose_t"] = t
            row = dict(t=round(t, 2), xyz=[round(float(v), 2) for v in drone - dock],
                       zoom_wait=int(getattr(agent, "zoom_wait", None) is not None), watch=int(getattr(agent, "watch", None) is not None),
                       homing=int(bool(getattr(agent, "homing", False))))
            try:
                row["hag"] = round(float(coverage.height_above_ground(env, ep, tuple(drone))), 1)
            except Exception:
                row["hag"] = None
            for key in ("feed", "zoom"):
                v = sensor_noise.shown_view(ep, key)
                if v is not None:
                    row[key] = dict(cam=v.feed, t=round(v.step * SIM_DT, 2), eye=[round(float(a - b), 2) for a, b in zip(v.eye, dock)],
                                    fwd=[round(float(a), 4) for a in v.forward], vfov=round(float(v.vertical_fov_deg), 2),
                                    w=int(v.width), h=int(v.height), sees=int(bool(v.sees)))
            poses.append(row)
        if t - st["last_t"] >= 1.0 - 1e-6 and ep.theft is not None:
            st["last_t"] = t
            row = [round(t, 1), [round(float(drone[0] - dock[0]), 1), round(float(drone[1] - dock[1]), 1), round(float(drone[2] - dock[2]), 1)]]
            for man in ep.theft.men:
                fr = man.actor.at(t)
                if fr.index < 0:
                    row.append(None)
                    continue
                d = float(np.linalg.norm(drone - np.array([fr.x, fr.y, drone[2]])))
                row.append([round(float(fr.x - dock[0]), 1), round(float(fr.y - dock[1]), 1), str(fr.stage)[:20],
                            int(bool(ep.theft.site.holds(fr.x, fr.y))), int(bool(man.hears)), man.reacting or "", round(d, 1)])
            timeline.append(row)
        return action

    agent.act = act
    C130.C_main_patch(agent)                     # close-up reads with the truth
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    out = dict(seed=str(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               truth_reports=track.get("reports", []), reads=C130.READS, end=res["end"], landed=res["landed"],
               coverage=res["coverage"], max_h=res["max_h"], act_ms_p99=res["act_ms_p99"], act_ms_max=res["act_ms_max"],
               stages={str(k): v.get("stages", {}) for k, v in track.items() if k != "reports"})
    out["hear"] = {str(k): v for k, v in C.HEAR.items()}
    out["poses"] = poses
    out["timeline"] = timeline
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str, separators=(",", ":"))
    print(json.dumps({k: out[k] for k in ("seed", "night", "threats", "valid", "fa", "missed", "verdicts", "end", "coverage")}))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
