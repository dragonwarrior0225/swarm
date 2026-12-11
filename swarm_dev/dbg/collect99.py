"""collect60 + every man's hearing story: for each man, the first moment he hears the drone (time, 3D distance, his
reach, drone and man xy, drone heading, wind angle factor, whether a picture had shown him inside before), when a
picture first shows him inside, and when he starts each reaction.  python dbg/collect99.py AGENT_PY SEED OUT_JSON"""
import json, sys, math
sys.path.insert(0, "/root/swarm_dev")
sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import theft as T, wind as W
import collect60

HEAR = {}
_orig_notice = T._notice
def notice(man, theft, t, distance, reach, airborne, seen):
    was = man.hears
    _orig_notice(man, theft, t, distance, reach, airborne, seen)
    env = collect60.G.get("env")
    n = theft.men.index(man)
    rec = HEAR.setdefault(n, {"first_hear": None, "seen_at": None, "reactions": []})
    if man.seen_at is not None and rec["seen_at"] is None:
        rec["seen_at"] = round(man.seen_at, 2)
    if man.hears and not was and rec["first_hear"] is None and env is not None:
        drone = np.asarray(env.pos[0], dtype=float)
        ep = env._solar
        fr = man.actor.at(t)
        st = None
        rec["first_hear"] = dict(t=round(t, 2), dist=round(float(distance), 1), reach=round(float(reach), 1),
                                 base=round(man.thief.hear_m, 1), seen_before=man.seen_at is not None,
                                 drone=[round(float(drone[0] - ep.dock_position[0]), 1), round(float(drone[1] - ep.dock_position[1]), 1), round(float(drone[2]), 1)],
                                 man=[round(float(fr.x - ep.dock_position[0]), 1), round(float(fr.y - ep.dock_position[1]), 1)],
                                 stage=str(fr.stage)[:16], reaction=man.thief.reaction, bolts=bool(man.thief.bolts_unseen))
    if man.reacting and (not rec["reactions"] or rec["reactions"][-1][1] != man.reacting):
        rec["reactions"].append([round(t, 2), man.reacting])
T._notice = notice

if __name__ == "__main__":
    agent_path, seed, out_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    collect60.main(agent_path, seed, out_path)
    d = json.load(open(out_path))
    d["hear"] = {str(k): v for k, v in HEAR.items()}
    d["weather"] = None
    json.dump(d, open(out_path, "w"), default=str)
