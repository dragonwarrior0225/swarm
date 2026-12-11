"""Fly an agent and save a 256x128 crop of every thief in every close-up it takes, with who he is, how he is dressed and
from how far (development only).  python dbg/collect_crops.py AGENT_PY SEED OUT_NPZ"""
import json, math, sys
sys.path.insert(0, "/root/swarm_dev")
import numpy as np, cv2
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise, intruders
from swarm.challenge_families.solar_patrol import theft as theft_mod

TOPS = list(theft_mod.__dict__.get("TOPS", {}) or intruders.TOPS)
G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab

def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0

def attrs(dress, cat):
    g = dress["garments"]
    def pick(options, default=""):
        for o in options:
            if o in g: return o
        return default
    top = pick(list(intruders.TOPS)); bottom = pick(list(intruders.BOTTOMS)); shoes = pick(list(intruders.SHOES))
    mask = pick(list(intruders.MASKS)); head = pick(["beanie", "cap", "hair_short"])
    back = "backpack" if any(x.startswith("backpack") for x in g) else ("coil" if any(x.startswith("cable_coil") for x in g) else "")
    def colour_idx(garment):
        if not garment: return -1
        piece = cat.pieces[garment][0]
        val = dress["colours"].get(piece["file"])
        opts = piece["colours"]
        return int(min(range(len(opts)), key=lambda i: sum((a - b) ** 2 for a, b in zip(opts[i], val)))) if val is not None else -1
    backg = next((x for x in g if x.startswith("backpack") or x.startswith("cable_coil")), "")
    return dict(top=top, top_c=colour_idx(top), bottom=bottom, bottom_c=colour_idx(bottom), shoes=shoes, mask=mask,
                head=head, head_c=colour_idx(head), back=back, back_c=colour_idx(backg), build=dress["build"],
                gloves=int("gloves" in g), cutters=int("bolt_cutters" in g),
                top_rgb=dress["colours"].get(cat.pieces[top][0]["file"]) if top else None)

def main(agent_path, seed, out):
    agent = harness.load_agent(agent_path)
    cat = intruders.catalogue()
    crops, meta, last = [], [], {"v": None}
    base = agent._zoom_back
    def zoom_back(observation, state):
        base(observation, state)
        env = G["env"]; ep = env._solar
        view = sensor_noise.shown_view(ep, "zoom")
        if view is None or view is last["v"] or ep.theft is None:
            return
        last["v"] = view
        img = np.asarray(observation["zoom"])
        if not img.any():
            return
        labs = [l for l in harness._labels(env, ep, view, harness._owners(ep)) if l[0] == "thief"]
        if not labs:
            return
        dets = [d for d in agent.zoom_net(img) if d[0] == 0 and d[1] >= 0.3]
        H, W = img.shape[:2]
        u8 = (img * 255).round().clip(0, 255).astype(np.uint8)
        for k, ident, l, t, r, b, inside in labs:
            if b - t < 24 or r - l < 6:
                continue
            m = max(((iou(d[2:], (l, t, r, b)), d) for d in dets), default=(0.0, None), key=lambda z: z[0])
            box, src = ((m[1][2], m[1][3], m[1][4], m[1][5]), "net") if m[0] >= 0.5 else ((l, t, r, b), "truth")
            L, T, R, B = max(0, int(box[0])), max(0, int(box[1])), min(W, int(box[2])), min(H, int(box[3]))
            if R - L < 6 or B - T < 12:
                continue
            crops.append(cv2.resize(u8[T:B, L:R], (128, 256), interpolation=cv2.INTER_AREA if (B - T) > 256 else cv2.INTER_LINEAR))
            man = ep.theft.men[ident]
            fr = man.actor.at(view.step * SIM_DT)
            eye = np.asarray(view.eye, dtype=float)
            rng = math.hypot(fr.x - eye[0], fr.y - eye[1])
            meta.append(dict(seed=int(seed), man=int(ident), night=bool(env._sun.night), step=int(view.step),
                             src=src, px=round(float(B - T), 1), box=[round(float(v), 1) for v in box], truth=[round(float(v), 1) for v in (l, t, r, b)],
                             range=round(rng, 1), height=round(float(eye[2] - fr.z) if hasattr(fr, "z") else 0.0, 1),
                             inside=bool(inside), stage=str(fr.stage), attrs=attrs(man.thief.dress, cat)))
    agent._zoom_back = zoom_back
    res = harness.run(agent_path, seed, agent=agent)
    np.savez_compressed(out, crops=np.array(crops, dtype=np.uint8).reshape(-1, 256, 128, 3), meta=json.dumps(meta))
    print(json.dumps(dict(seed=int(seed), crops=len(crops), men=len(set(m["man"] for m in meta)), verdicts=[v[3] for v in res["verdicts"]])))

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
