"""How well a man is seen from a stand-off (development only).

The drone stays docked, so nobody reacts. For each thief inside the fence at several times, main frames (thermal, and
colour) and a 7x close-up are drawn from eyes 25-110 m away at 18 m over the ground, in random directions, each aimed
so that he sits somewhere in the frame. Logged per view: range, bearing against the nearest table's long side, the
judge's box of him in each picture, and what the agent's detectors make of it.

  python dbg/vis_study.py SEED OUT_JSON [SAVE_DIR]
"""
import contextlib, io, json, math, sys, os
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np
from dataclasses import replace
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import zoom, camera, sensor_noise, decoys
from swarm.challenge_families.solar_patrol import theft as theft_mod
import harness

seed, out = int(sys.argv[1]), sys.argv[2]
save = sys.argv[3] if len(sys.argv) > 3 else None
agent_mod = harness.load_agent.__globals__["importlib"].util.spec_from_file_location("ag", "/root/swarm_dev/v60/drone_agent.py")
ag = harness.load_agent.__globals__["importlib"].util.module_from_spec(agent_mod); agent_mod.loader.exec_module(ag)
det_th, det_day, det_ncol, det_zoom = ag.Detector("model_night.onnx"), ag.Detector("model_day.onnx"), ag.Detector("model_night_colour.onnx"), ag.Detector("model_zoom.onnx")

with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
night = bool(env._sun.night)
if ep.theft is None:
    json.dump(dict(seed=seed, night=night, rows=[]), open(out, "w")); sys.exit(0)
sm = np.asarray(obs["site_map"], dtype=float)
off = 1 + 2 * 64 + 1 + 2 * 64
nt = int(round(sm[off])); tables = sm[off + 1:off + 1 + 5 * nt].reshape(nt, 5)
dock = np.asarray(ep.dock_position, dtype=float)
ep.zoom["night_mode"] = "on"; ep.zoom["night_vision"] = night
ep.camera["night_mode"] = "on"
owners = harness._owners(ep)
rng = np.random.default_rng((seed * 11 + 5) % (2 ** 32))
TH_V = camera.vertical_fov_deg(camera.THERMAL_DIAGONAL_FOV_DEG, 640, 512)
CO_V = camera.vertical_fov_deg(camera.WIDE_DIAGONAL_FOV_DEG, 640, 480)
Z_V = camera.vertical_fov_deg(zoom.LENS_DIAGONAL_FOV_DEG[7], 640, 480)


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    s = w * h; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s
    return s / u if u > 0 else 0.0


def view(feed, eye, aim, w, h, vfov, step):
    fwd = aim - eye; fwd /= np.linalg.norm(fwd)
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    return camera.View(feed=feed, eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=w, height=h, vertical_fov_deg=vfov, sees=True, step=step)


def best(dets, box):
    """The person detection best overlapping the judge's box: (score, iou), and the top person score anywhere."""
    ps = [d for d in dets if d[0] == 0]
    m = max(((iou(d[2:6], box), d[1]) for d in ps), default=(0.0, 0.0))
    return [round(float(m[1]), 3), round(float(m[0]), 3)]


rows, k = [], 0
men = ep.theft.men
first = min(ep.theft.story.due_s(n) for n in range(len(men)))
times = sorted(set(float(t) for t in np.linspace(max(40.0, first + 50.0), 380.0, 4)))
for t in times:
    step = int(round(t / SIM_DT))
    for n, man in enumerate(men):
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE or not ep.theft.site.holds(fr.x, fr.y):
            continue
        g = theft_mod._ground(env, ep, fr.x, fr.y)
        body = np.array([fr.x, fr.y, g + 0.9])
        rel = np.array([fr.x, fr.y]) - dock[:2]
        tb = tables[np.argmin(np.hypot(tables[:, 0] - rel[0], tables[:, 1] - rel[1]))] if nt else None
        for r in (25.0, 40.0, 55.0, 70.0, 90.0, 110.0):
            for _ in range(2):
                az = rng.uniform(0, 2 * math.pi)
                ex, ey = fr.x + r * math.sin(az), fr.y + r * math.cos(az)
                eg = theft_mod._ground(env, ep, ex, ey)
                if not np.isfinite(eg):
                    continue
                eye = np.array([ex, ey, eg + 18.0])
                rel_az = None if tb is None else round(float(abs(((math.degrees(az) - tb[4]) + 90.0) % 180.0 - 90.0)), 1)
                row = dict(t=round(t, 1), man=n, r=r, az=round(math.degrees(az), 1), rel_az=rel_az, stage=str(fr.stage),
                           dz=round(float(eye[2] - body[2]), 1))
                # thermal main frame, the man somewhere in the middle half of it
                for feed, w, h, vfov in (("thermal", 640, 512, TH_V), ("colour", 640, 480, CO_V)):
                    jit = np.array([rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2)]) * 2 * math.tan(math.radians(vfov / 2)) * r
                    side = np.array([math.cos(az), -math.sin(az), 0.0])
                    aim = body + side * jit[0] + np.array([math.sin(az), math.cos(az), 0.0]) * (-jit[1] * 2.0)
                    shot = view(feed, eye, aim, w, h, vfov, step)
                    try:
                        theft_mod.show(env, ep, shot); decoys.place(env, ep, step, [shot])
                        if feed == "thermal":
                            frame, objects = camera._thermal_frame(env, ep, shot); ep.camera["captures"] += 1
                            img = np.asarray(frame, dtype=np.float32)
                        else:
                            frame, objects = camera.colour_frame(env, shot, camera.night_camera(env, camera.WIDE_LENS, shot, True, ep.seed, k), byte_frame=True)
                            img = np.asarray(sensor_noise.stream_look(frame), dtype=np.float32)[:, :, :3]
                    except Exception as exc:  # noqa: BLE001
                        row[feed + "_err"] = str(exc)[:80]; continue
                    k += 1
                    labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
                    mine = [l for l in labs if l[0] == "thief" and l[1] == n]
                    key = "th" if feed == "thermal" else "co"
                    if not mine:
                        row[key] = None; continue
                    box = [float(v) for v in mine[0][2:6]]
                    row[key] = [round(v, 1) for v in box]
                    dets = (det_th if feed == "thermal" else (det_ncol if night else det_day))(img)
                    row[key + "_det"] = best(dets, box)
                    if save and feed == "thermal" and len(rows) % 7 == 0:
                        import cv2
                        cx, cy = int((box[0] + box[2]) / 2), int((box[1] + box[3]) / 2)
                        x0, y0 = max(0, min(640 - 160, cx - 80)), max(0, min(512 - 160, cy - 80))
                        crop = (img[y0:y0 + 160, x0:x0 + 160, 0] * 255).astype(np.uint8)
                        crop = cv2.resize(crop, (480, 480), interpolation=cv2.INTER_NEAREST)
                        os.makedirs(save, exist_ok=True)
                        cv2.imwrite(os.path.join(save, f"{seed % 100000}_{len(rows)}_r{int(r)}_{'n' if night else 'd'}.png"), crop)
                # the 7x close-up, aimed at his body with the agent's usual aiming error
                aim = body + rng.normal(0, 0.3 + 0.008 * r, 3) * np.array([1, 1, 0.4])
                shot = view("colour", eye, aim, 640, 480, Z_V, step)
                try:
                    decoys.place(env, ep, step, [shot])
                    frame, objects = zoom._draw(env, ep, shot, 7)
                    img = np.asarray(sensor_noise.stream_look(frame), dtype=np.float32)[:, :, :3]
                    labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
                    mine = [l for l in labs if l[0] == "thief" and l[1] == n]
                    if mine:
                        box = [float(v) for v in mine[0][2:6]]
                        row["zo"] = [round(v, 1) for v in box]; row["zo_det"] = best(det_zoom(img), box)
                    else:
                        row["zo"] = None
                except Exception as exc:  # noqa: BLE001
                    row["zo_err"] = str(exc)[:80]
                rows.append(row)
json.dump(dict(seed=seed, night=night, rows=rows), open(out, "w"))
env.close()
print(json.dumps(dict(seed=seed, night=night, rows=len(rows))))
