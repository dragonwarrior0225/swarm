"""Fly a v200-style agent (day: legacy, night: NightPatrol) with the truth logged (dev only):
  - the judged reports with who each box was on, stages, hearing story (as collect123);
  - at night: the patrol's own log, and for every thermal frame it read the judge's boxes of every thief and dog
    (size, inside) beside the agent's detections and where it placed them;
  - every man's place, stage, hears / reacting and distance to the drone each second.
  python dbg/collect200.py AGENT_PY SEED OUT_JSON"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise, coverage
import collect123 as C


def main(agent_path, seed, out_path):
    import os
    os.environ.setdefault("SP_N_DEBUG", "1")
    agent = harness.load_agent(agent_path)
    G = C.G
    frames, timeline = [], []
    st = {"fid": 0, "last_t": -1.0}
    base_act = agent.act

    def act(observation):
        action = base_act(observation)
        env = G.get("env")
        if env is None:
            return action
        ep = env._solar
        dock = np.asarray(ep.dock_position, dtype=float)
        drone = np.asarray(env.pos[0], dtype=float)
        night = getattr(agent, "night", None)
        if night is not None and agent.mode == "night" and night.frame_id != st["fid"]:
            st["fid"] = night.frame_id
            view = sensor_noise.shown_view(ep, "feed")
            if view is not None:
                labs = harness._labels(env, ep, view, harness._owners(ep))
                rows = []
                for l in labs:
                    if l[0] not in ("thief", "dog"):
                        continue
                    xy = None
                    if l[0] == "thief":
                        fr = ep.theft.men[int(l[1])].actor.at(view.step * SIM_DT)
                        xy = [round(float(fr.x - dock[0]), 1), round(float(fr.y - dock[1]), 1)]
                    rows.append([l[0], int(l[1]), round(float(l[2]), 1), round(float(l[3]), 1), round(float(l[4]), 1), round(float(l[5]), 1), int(bool(l[6])), xy])
                frames.append(dict(fid=night.frame_id, t=round(view.step * SIM_DT, 2), labs=rows,
                                   eye=[round(float(view.eye[0] - dock[0]), 2), round(float(view.eye[1] - dock[1]), 2), round(float(view.eye[2] - dock[2]), 2)],
                                   fwd=[round(float(v), 4) for v in view.forward]))
        cov = getattr(ep, "coverage", None)
        if cov is not None and "searched" in cov:
            if "first" not in st:
                st["first"] = np.full(len(cov["searched"]), -1.0)
                st["cells"] = np.asarray(cov["cells"], dtype=float) - dock
            new = cov["searched"] & (st["first"] < 0)
            st["first"][new] = ep.time_s
            st["path"] = st.get("path", [])
            if not st["path"] or ep.time_s - st["path"][-1][0] >= 0.5:
                st["path"].append([round(ep.time_s, 1), round(float(drone[0] - dock[0]), 1), round(float(drone[1] - dock[1]), 1), round(float(drone[2] - dock[2]), 1),
                                   str(getattr(getattr(agent, "night", None), "stage", ""))])
        if ep.time_s - st["last_t"] >= 1.0 and ep.theft is not None:
            st["last_t"] = ep.time_s
            row = [round(ep.time_s, 1), [round(float(drone[0] - dock[0]), 1), round(float(drone[1] - dock[1]), 1), round(float(drone[2] - dock[2]), 1)]]
            for n, man in enumerate(ep.theft.men):
                fr = man.actor.at(ep.time_s)
                if fr.index < 0:
                    row.append(None); continue
                d = float(np.linalg.norm(drone - np.array([fr.x, fr.y, drone[2]])))
                row.append([round(float(fr.x - dock[0]), 1), round(float(fr.y - dock[1]), 1), str(fr.stage)[:14], int(bool(ep.theft.site.holds(fr.x, fr.y))),
                            int(bool(man.hears)), str(man.reacting or ""), round(d, 1)])
            timeline.append(row)
        return action
    agent.act = act
    track = {}
    res = harness.run(agent_path, seed, agent=agent, track=track)
    night = getattr(agent, "night", None)
    out = dict(seed=str(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"],
               missed=res["missed"], score=res["score"], verdicts=[v[3] for v in res["verdicts"]],
               truth_reports=track.get("reports", []), end=res["end"], landed=res["landed"],
               coverage=res["coverage"], max_h=res["max_h"], act_ms_p99=res["act_ms_p99"], act_ms_max=res["act_ms_max"],
               stages={str(k): v.get("stages", {}) for k, v in track.items() if k != "reports"}, mode=getattr(agent, "mode", None))
    out["hear"] = {str(k): v for k, v in C.HEAR.items()}
    out["timeline"] = timeline
    if night is not None and getattr(agent, "mode", None) == "night":
        out["nlog"] = night.log
        out["nframes"] = night.frame_log
        out["tframes"] = frames
        out["ntracks"] = [dict(id=t["id"], xy=[round(float(t["xy"][0]), 1), round(float(t["xy"][1]), 1)], t=round(t["t"], 1), born=round(t["born"], 1),
                               hits=t["hits"], tall=t.get("tall"), sum_p=round(t["sum_p"], 2), sum_d=round(t["sum_d"], 2), best=round(t["best"], 2),
                               reported=t["reported"], rep_t=t["rep_t"], dead=t["dead"], man=t.get("man"), out_n=t.get("out_n"),
                               entry=t.get("entry"), born_in=None if t.get("born_in") is None else round(t["born_in"], 1)) for t in night.tracks][-300:]
        out["nmen"] = [dict(id=m["id"], t=round(m["t"], 1), xy=[round(float(m["xy"][0]), 1), round(float(m["xy"][1]), 1)], rep_t=m["rep_t"])
                       for m in getattr(night, "men", [])]
    if "first" in st:
        extra = {}
        if night is not None and getattr(night, "cov", None) is not None:
            extra = dict(acells=np.asarray(night.cells, dtype=float), acov=np.asarray(night.cov, dtype=bool))
        np.savez_compressed(out_path.replace(".json", "") + "_cov.npz", cells=st["cells"], first=st["first"], path=np.array([p[:4] for p in st["path"]], dtype=float),
                            stage=np.array([p[4] for p in st["path"]]), **extra)
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str)
    print(json.dumps({k: out[k] for k in ("seed", "night", "threats", "valid", "fa", "missed", "score", "verdicts", "end", "coverage", "max_h", "act_ms_p99", "act_ms_max", "mode")}))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
