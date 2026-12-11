"""Stand-off geometry probe (development only): from which direction can men inside the park be seen from 63-75 m?

The drone stays docked, so nobody reacts. Every 20 s from the crew's arrival to 228 s, for each man inside the fence, a
thermal frame is taken from each of up to 12 eyes 64-76 m from him (18 m over the ground, inside the fence or up to 4 m
outside it), one per 30-degree sector of bearing, aimed at him. Per frame: the judge's box of every man in it, and the
thermal detector's best score on him (IoU >= 0.5). The panel rows run east-west: the row angle of a view is 0 along
the rows and 90 across them.

  miner_env python dbg/an1207/station_probe.py SEED OUT_JSON [MODEL_ONNX]
"""
import contextlib, io, json, math, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np
from dataclasses import replace
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import camera, decoys
from swarm.challenge_families.solar_patrol import theft as theft_mod
import harness
from det import decode
import onnxruntime as ort

import os
ST_H = float(os.environ.get("ST_H", 18.0))          # the eye's height over the ground under it
seed, out = int(sys.argv[1]), sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else "/root/swarm_dev/models/therm_w25/model.onnx"
so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
sess = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"])
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
night = bool(env._sun.night)
if ep.theft is None:
    json.dump(dict(seed=str(seed), night=night, theft=False, shots=[]), open(out, "w")); sys.exit(0)
owners = harness._owners(ep)
VFOV = camera.vertical_fov_deg(camera.THERMAL_DIAGONAL_FOV_DEG, 640, 512)
sm = np.asarray(obs["site_map"], dtype=float)
count = int(round(sm[0])); fence = sm[1:1 + 2 * count].reshape(count, 2) + np.asarray(ep.dock_position[:2])


def inside_by(x, y):
    """Signed distance to the fence line: positive inside."""
    n, c, best = len(fence), False, 1e9
    for i in range(n):
        (x1, y1), (x2, y2) = fence[i], fence[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
        px, py = x2 - x1, y2 - y1
        u = min(1.0, max(0.0, ((x - x1) * px + (y - y1) * py) / max(1e-9, px * px + py * py)))
        best = min(best, math.hypot(x - (x1 + u * px), y - (y1 + u * py)))
    return best if c else -best


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def shoot(eye, target, step):
    to = np.asarray(target) - eye
    heading = math.atan2(to[0], to[1]); tilt = math.atan2(to[2], math.hypot(to[0], to[1]))
    tilt = float(np.clip(tilt, math.radians(-80.0), math.radians(-5.0)))
    fwd = np.array([math.sin(heading) * math.cos(tilt), math.cos(heading) * math.cos(tilt), math.sin(tilt)])
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    shot = camera.View(feed="thermal", eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=640, height=512, vertical_fov_deg=VFOV, sees=True, step=step)
    theft_mod.show(env, ep, shot)
    decoys.place(env, ep, step, [shot])
    frame, objects = camera._thermal_frame(env, ep, shot)
    img = (np.asarray(frame) * 255).round().clip(0, 255).astype(np.uint8)
    labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
    x = (img.astype(np.float32) / 255.0).reshape(1, 1, 512, 640)
    dets = [q for q in decode(sess.run(None, {"x": x})[0][0], thresh=0.2) if q[0] == 0]
    return labs, dets, math.degrees(tilt)


story = ep.theft.story
men = ep.theft.men
site = ep.theft.site
hole = np.asarray(story.hole, dtype=float)
t0 = min(story.due_s(n) for n in range(len(men)))
shots = []
for t in np.arange(max(20.0, t0 + 20.0), 228.1, 20.0):
    step = int(round(t / SIM_DT))
    pos = {}
    for n, man in enumerate(men):
        fr = man.actor.at(float(t))
        if fr.index != theft_mod.GONE and site.holds(fr.x, fr.y):
            pos[n] = (float(fr.x), float(fr.y), str(getattr(fr, "act", getattr(fr, "name", ""))))
    for n, (x, y, act) in pos.items():
        g = theft_mod._ground(env, ep, x, y)
        # one eye per 30-degree sector: the place nearest 66 m from him that is flyable and out of every man's earshot
        for k in range(12):
            az = math.radians(30.0 * k)
            best = None
            for r in (66.0, 64.0, 68.0, 70.0, 72.0, 74.0, 76.0):
                ex, ey = x + r * math.sin(az), y + r * math.cos(az)
                if inside_by(ex, ey) < -4.0:
                    continue
                if any(math.hypot(ex - q[0], ey - q[1]) < 63.0 for q in pos.values()):
                    continue
                eg = theft_mod._ground(env, ep, ex, ey)
                if not np.isfinite(eg):
                    continue
                best = (ex, ey, eg, r)
                break
            if best is None:
                continue
            ex, ey, eg, r = best
            eye = np.array([ex, ey, eg + ST_H])
            try:
                labs, dets, tilt = shoot(eye, (x, y, g + 0.9), step)
            except Exception as exc:  # noqa: BLE001
                print("draw failed", exc, file=sys.stderr)
                continue
            seen = []
            for (kind, ident, l, tt, rr, b, _ins) in labs:
                if kind != "thief" or ident not in pos:
                    continue
                best_s = max((q[1] for q in dets if iou(q[2:6], (l, tt, rr, b)) >= 0.5), default=0.0)
                seen.append((int(ident), round(l, 1), round(tt, 1), round(rr, 1), round(b, 1), round(float(best_s), 3)))
            dx, dy = x - ex, y - ey
            shots.append(dict(t=float(t), man=n, at=[round(x, 1), round(y, 1)], eye=[round(ex, 1), round(ey, 1)], r=r, bearing=30 * k,
                              row_angle=round(math.degrees(math.atan2(abs(dy), abs(dx))), 1), tilt=round(tilt, 1),
                              hole_m=round(float(np.hypot(x - hole[0], y - hole[1])), 1), seen=seen,
                              others=sum(1 for q in dets if q[1] >= 0.5 and not any(iou(q[2:6], s[1:5]) >= 0.2 for s in seen))))
json.dump(dict(seed=str(seed), night=night, theft=True, crew=len(men), hole=[round(float(v), 1) for v in hole], t0=float(t0),
               style=story.style, shots=shots), open(out, "w"))
env.close()
print(json.dumps(dict(seed=str(seed), shots=len(shots))))
