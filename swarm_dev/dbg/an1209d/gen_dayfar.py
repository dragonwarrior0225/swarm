"""Day far frames for training a stand-off FINDER (development only, 2026-12-09); gen_daystand.py without the zoom frames,
with dogs / decoys and random views added, ranges 25-115 m, eyes 15.5-20 m up. Thermal and colour main frames from the same
eye (each with its own aim offset).   python dbg/an1209d/gen_dayfar.py SEED OUT_PKL_GZ [TIMES] [EYES_PER_MAN]

(original notes) Day stand-off views: what each camera shows of a thief at work from 40-100 m.

The drone stays docked, so nobody reacts: every man is shown as a patrol that keeps beyond earshot finds him. At TIMES
moments with a man inside, each inside man is looked at from eyes inside the fence 17-19 m over the ground, one eye in
each range band (40-55, 55-70, 70-85, 85-100 m); from each eye: a thermal main frame and a colour main frame with him
anywhere in the middle 60 % of the picture, and a 7x and a 3x zoom frame aimed at him with the agent's aiming error.
Frames are in train62.py's recorded-frame format with `sensor`, `range`, `man` added; every object carries the box the
judge reads.

  python dbg/an1209d/gen_daystand.py SEED OUT_PKL_GZ [TIMES]
"""
import contextlib, gzip, io, json, math, pickle, sys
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
TIMES = int(sys.argv[3]) if len(sys.argv) > 3 else 7
EYES = int(sys.argv[4]) if len(sys.argv) > 4 else 3
BANDS = ((40.0, 55.0), (55.0, 70.0), (70.0, 85.0), (85.0, 100.0))
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
night = bool(env._sun.night)
ep.zoom["night_mode"] = "on" if night else "off"
ep.zoom["night_vision"] = night
owners = harness._owners(ep)
rng = np.random.default_rng((seed * 29 + 11) % (2 ** 32))
sm = np.asarray(obs["site_map"], dtype=float)
count = int(round(sm[0])); fence = sm[1:1 + 2 * count].reshape(count, 2) + np.asarray(ep.dock_position[:2])
frames = []
SPEC = {"thermal": (camera.vertical_fov_deg(camera.THERMAL_DIAGONAL_FOV_DEG, 640, 512), 640, 512),
        "colour": (camera.vertical_fov_deg(camera.WIDE_DIAGONAL_FOV_DEG, 640, 480), 640, 480)}


def inside(x, y):
    n, c = len(fence), False
    for i in range(n):
        (x1, y1), (x2, y2) = fence[i], fence[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def keep(shot, objects, img, sensor, step, eye, r, man, image):
    labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
    eg = theft_mod._ground(env, ep, eye[0], eye[1])
    frames.append(dict(decision=0, image=image, feed="thermal" if sensor == "thermal" else "colour", step=step, img=img,
                       labels=labs, hag=float(eye[2] - eg), night=night, state=None, aim="thief", range=round(r, 1),
                       sensor=sensor, man=man, eye=[round(float(v), 2) for v in eye]))


def wide(sensor, eye, target, step, r, man):
    vfov, W, H = SPEC[sensor]
    half_v = math.radians(vfov / 2.0); half_h = math.atan(math.tan(half_v) * W / H)
    to = np.asarray(target) - eye
    bearing = math.degrees(math.atan2(to[0], to[1])); dep = math.degrees(math.atan2(to[2], math.hypot(to[0], to[1])))
    heading = bearing + math.degrees(half_h) * rng.uniform(-0.6, 0.6)
    tilt = float(np.clip(dep + math.degrees(half_v) * rng.uniform(-0.6, 0.6), -80.0, -3.0))
    h, t = math.radians(heading), math.radians(tilt)
    fwd = np.array([math.sin(h) * math.cos(t), math.cos(h) * math.cos(t), math.sin(t)])
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    shot = camera.View(feed=sensor, eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=W, height=H, vertical_fov_deg=vfov, sees=True, step=step)
    try:
        theft_mod.show(env, ep, shot)
        decoys.place(env, ep, step, [shot])
        if sensor == "thermal":
            frame, objects = camera._thermal_frame(env, ep, shot)
            img = (np.asarray(frame) * 255).round().clip(0, 255).astype(np.uint8)
        else:
            frame, objects = camera.colour_frame(env, shot, camera.night_camera(env, camera.WIDE_LENS, shot, night, ep.seed,
                                                                                ep.camera["captures"]), byte_frame=True)
            img = (np.asarray(sensor_noise.stream_look(frame)) * 255).round().clip(0, 255).astype(np.uint8)[:, :, :3]
        ep.camera["captures"] += 1
    except Exception as exc:  # noqa: BLE001
        print("draw failed", sensor, exc, file=sys.stderr)
        return
    keep(shot, objects, img, sensor, step, eye, r, man, "feed")


def close(lens, eye, target, step, r, man):
    vfov = camera.vertical_fov_deg(zoom.LENS_DIAGONAL_FOV_DEG[lens], 640, 480)
    aim = np.asarray(target, dtype=float) + rng.normal(0, 0.6 + 0.01 * r, 3) * np.array([1, 1, 0.4])
    fwd = aim - eye; fwd /= np.linalg.norm(fwd)
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    shot = camera.View(feed="colour", eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=640, height=480, vertical_fov_deg=vfov, sees=True, step=step)
    try:
        decoys.place(env, ep, step, [shot])
        frame, objects = zoom._draw(env, ep, shot, lens)
    except Exception as exc:  # noqa: BLE001
        print("draw failed zoom", lens, exc, file=sys.stderr)
        return
    img = (np.asarray(sensor_noise.stream_look(frame)) * 255).round().clip(0, 255).astype(np.uint8)[:, :, :3]
    keep(shot, objects, img, "zoom%d" % lens, step, eye, r, man, "zoom")


men = ep.theft.men if ep.theft is not None else []
first = min((ep.theft.story.due_s(n) for n in range(len(men))), default=0.0)
times = sorted(set(float(t) for t in np.linspace(max(30.0, first + 20.0), 380.0, TIMES)))
lo_xy, hi_xy = fence.min(0), fence.max(0)


def eye_near(x, y, lo, hi):
    for _ in range(20):
        r, az = float(rng.uniform(lo, hi)), rng.uniform(0, 2 * math.pi)
        ex, ey = x + r * math.sin(az), y + r * math.cos(az)
        if not inside(ex, ey):
            continue
        eg = theft_mod._ground(env, ep, ex, ey)
        if np.isfinite(eg):
            return np.array([ex, ey, eg + rng.uniform(15.5, 20.0)]), r
    return None, None


for t in times:
    step = int(round(t / SIM_DT))
    for n, man in enumerate(men):
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE:
            continue
        g = theft_mod._ground(env, ep, fr.x, fr.y)
        target = np.array([fr.x, fr.y, g + 0.9])
        for _ in range(EYES):
            eye, r = eye_near(fr.x, fr.y, 25.0, 115.0)
            if eye is None:
                continue
            for sensor in ("thermal", "colour"):
                wide(sensor, eye, target, step, r, n)
    for pos in decoys.positions(ep, step):
        if rng.random() < 0.7:
            eye, r = eye_near(pos[0], pos[1], 20.0, 110.0)
            if eye is not None:
                for sensor in ("thermal", "colour"):
                    wide(sensor, eye, np.array([pos[0], pos[1], pos[2] + 0.3]), step, r, -1)
    for _ in range(2):
        for _try in range(20):
            ex, ey = rng.uniform(lo_xy[0], hi_xy[0]), rng.uniform(lo_xy[1], hi_xy[1])
            if inside(ex, ey):
                break
        else:
            continue
        eg = theft_mod._ground(env, ep, ex, ey)
        if np.isfinite(eg):
            eye = np.array([ex, ey, eg + rng.uniform(15.5, 20.0)])
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(20.0, 110.0)
            tx, ty = ex + d * math.sin(a), ey + d * math.cos(a)
            tg = theft_mod._ground(env, ep, tx, ty)
            if np.isfinite(tg):
                for sensor in ("thermal", "colour"):
                    wide(sensor, eye, np.array([tx, ty, tg + 0.5]), step, d, -2)
with gzip.open(out, "wb", compresslevel=3) as fh:
    pickle.dump(dict(result=dict(seed=seed, night=night), frames=frames), fh)
env.close()
print(json.dumps(dict(seed=seed, frames=len(frames), night=night, times=len(times))))
