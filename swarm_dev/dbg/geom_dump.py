"""The park as the agent knows it and the theft as the seed wrote it, without flying the patrol (dev only):
fence, loop ring, hole, way in, crew.  python dbg/geom_dump.py AGENT_PY SEED OUT_JSON"""
import json, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np
import harness
import collect123 as C

def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    try:
        harness.run(agent_path, seed, agent=agent, max_decisions=25)
    except Exception as e:  # noqa: BLE001
        print("run", repr(e))
    env = C.G.get("env"); ep = env._solar
    dock = np.asarray(ep.dock_position, dtype=float)[:2]
    night = getattr(agent, "night", None)
    out = dict(seed=str(seed), mode=getattr(agent, "mode", None))
    if night is not None and night.fence is not None:
        out["fence"] = np.round(night.fence, 2).tolist(); out["ring"] = np.round(night.ring, 2).tolist()
    L = getattr(agent, "legacy", None)
    if "ring" not in out and night is not None and L is not None and night.ring_world is not None and getattr(L, "park", None) is not None:
        try:
            out["ring"] = np.round(night.ring_world - np.asarray(L.park.off, dtype=np.float64)[None, :], 2).tolist(); out["park_ok"] = bool(L.park.ok)
        except Exception as e:  # noqa: BLE001
            out["ring_err"] = repr(e)
    if L is not None and getattr(L, "fence", None) is not None:
        out["lfence"] = np.round(np.asarray(L.fence, float), 2).tolist()
    if ep.theft is not None:
        s = ep.theft.story
        out.update(hole=np.round(s.hole[:2] - dock, 2).tolist(), inward=np.round(s.inward[:2], 4).tolist(), along=np.round(np.array(s.opening.along)[:2], 4).tolist(),
                   way=s.way, style=s.style, arrive=round(float(s.arrive_s), 1), second=round(float(s.second_s), 1), crew=len(s.thieves),
                   first=int(s.first_group), hinge=int(s.hinge),
                   men=[dict(start=np.round(np.array(t.start)[:2] - dock, 1).tolist(), gait=t.gait, pace=round(float(t.pace), 2),
                             hole_work=round(float(t.hole_work_s), 1), lookout=None if getattr(t, "lookout", None) is None else np.round(np.array(t.lookout)[:2] - dock, 1).tolist(),
                             wait=round(float(getattr(t, "wait_s", 0.0)), 1), late=round(float(getattr(t, "late_s", 0.0)), 1)) for t in s.thieves])
    json.dump(out, open(out_path, "w"))
    print(seed, out.get("way"), out.get("style"), out.get("crew"))

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
