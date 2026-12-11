"""Thermal identity crops (dev only): fly an agent and save, from every thermal feed frame it is shown, the crop of each
thief the judge can see (longer box side >= MIN_PX), with who he is, his outfit, pose stage and range. For a night
appearance model on the thermal camera (garments have their own temperatures: intruders.py).
  python dbg/collect_thid.py AGENT_PY SEED OUT_JSON      -> OUT_JSON (summary + per-crop rows) and OUT_JSON[:-5] + ".npz" (crops)
Crops are uint8, top-left aligned in a SIDE x SIDE canvas (bigger crops are scaled down to fit); rows give the true size."""
import json, sys, math, os
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm_dev/dbg")
import numpy as np, cv2
import harness
import collect123 as C
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise

MIN_PX, SIDE, MARGIN, PER_MAN = 26, 112, 4, 400
STOP_S = float(os.environ.get("THID_STOP_S", 0))          # smoke test: end the patrol at this time


class Stop(Exception):
    pass


def main(agent_path, seed, out_path):
    agent = harness.load_agent(agent_path)
    base = agent.act
    last = {"v": None}
    crops, rows, seen = [], [], {}

    def act(observation):
        action = base(observation)
        env = C.G.get("env")
        if env is None:
            return action
        ep = env._solar
        if STOP_S and ep.time_s > STOP_S:
            raise Stop()
        if ep.theft is None:
            return action
        view = sensor_noise.shown_view(ep, "feed")
        if view is None or view is last["v"]:
            return action
        last["v"] = view
        if view.feed != "thermal":
            return action
        img = np.asarray(observation["thermal"])
        if img.ndim == 3:
            img = img[:, :, 0]
        img8 = np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8)
        H, W = img8.shape[:2]
        drone = np.asarray(env.pos[0], dtype=float)
        dock = np.asarray(ep.dock_position, dtype=float)
        labs = harness._labels(env, ep, view, harness._owners(ep))
        for l in labs:
            if l[0] != "thief":
                continue
            k = int(l[1]); x0, y0, x1, y1 = [float(v) for v in l[2:6]]
            if max(x1 - x0, y1 - y0) < MIN_PX:
                continue
            seen[k] = seen.get(k, 0) + 1
            if seen[k] > PER_MAN and seen[k] % 3:            # long stays: keep every third crop past the cap
                continue
            a, b = max(0, int(math.floor(y0)) - MARGIN), min(H, int(math.ceil(y1)) + MARGIN)
            c, e = max(0, int(math.floor(x0)) - MARGIN), min(W, int(math.ceil(x1)) + MARGIN)
            cr = img8[a:b, c:e]
            if cr.size == 0:
                continue
            scale = 1.0
            if max(cr.shape) > SIDE:
                scale = SIDE / float(max(cr.shape))
                cr = cv2.resize(cr, (max(1, int(round(cr.shape[1] * scale))), max(1, int(round(cr.shape[0] * scale)))), interpolation=cv2.INTER_AREA)
            canvas = np.zeros((SIDE, SIDE), dtype=np.uint8)
            canvas[:cr.shape[0], :cr.shape[1]] = cr
            man = ep.theft.men[k]
            fr = man.actor.at(view.step * SIM_DT)
            crops.append(canvas)
            rows.append([k, round(ep.time_s, 1), cr.shape[0], cr.shape[1], round(scale, 3), [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)],
                         int(bool(l[6])), str(fr.stage)[:20] if fr.index >= 0 else "", round(float(np.hypot(fr.x - drone[0], fr.y - drone[1])), 1),
                         int(bool(man.hears)), man.reacting or "", [round(float(fr.x - dock[0]), 1), round(float(fr.y - dock[1]), 1)],
                         [c, a]])
        return action

    agent.act = act
    try:
        res = harness.run(agent_path, seed, agent=agent)
    except Stop:
        res = dict(night=None, threats=None, valid=None, false_alarms=None, missed=None, verdicts=[], end="stopped", landed=None)
    env = C.G.get("env"); ep = env._solar
    men = []
    for k, man in enumerate(ep.theft.men if ep.theft is not None else []):
        d = man.thief.dress
        men.append(dict(man=k, role=man.thief.role, build=str(d.get("build")), garments=list(d.get("garments", [])),
                        colours={str(a): [round(float(v), 3) for v in b] if isinstance(b, (list, tuple)) else str(b) for a, b in d.get("colours", {}).items()},
                        skin=str(d.get("skin")), reaction=man.thief.reaction))
    np.savez_compressed(out_path[:-5] + ".npz", crops=np.stack(crops) if crops else np.zeros((0, SIDE, SIDE), np.uint8))
    out = dict(seed=str(seed), night=res["night"], threats=res["threats"], valid=res["valid"], fa=res["false_alarms"], missed=res["missed"],
               verdicts=[v[3] for v in res["verdicts"]], end=res["end"], landed=res["landed"], men=men, rows=rows,
               cols=["man", "t", "h", "w", "scale", "judge_box", "inside", "stage", "ground_range_m", "hears", "reacting", "xy_dock", "crop_origin_xy"])
    with open(out_path, "w") as fh:
        json.dump(out, fh, default=str, separators=(",", ":"))
    print(json.dumps(dict(seed=str(seed), crops=len(crops), per_man={k: v for k, v in seen.items()}, missed=res["missed"], fa=res["false_alarms"])))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
