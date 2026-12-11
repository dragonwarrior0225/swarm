"""Render thermal main frames for training the far-sighted thermal detector, in train62.py's recorded-frame format
(development only).

The drone stays docked, so nobody reacts: every man is shown at work, as a patrol that looks far ahead finds him.
Thermal frames carry no stream compression, so these are the frames a patrol would get from the same pose. At several
times, frames are taken from eyes inside the fence, 15.5-20 m over the ground: around each thief and each dog from
15-130 m away with him anywhere in the frame, and from random places looking anywhere (tilt -8 to -55 degrees). Every
object is labelled with the box the judge reads.

  python dbg/gen_thermal.py SEED OUT_PKL_GZ [VIEWS_PER_MAN]
"""
import contextlib, gzip, io, json, math, pickle, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np
from dataclasses import replace
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import camera, decoys
from swarm.challenge_families.solar_patrol import theft as theft_mod
import harness

seed, out = int(sys.argv[1]), sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 3
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
night = bool(env._sun.night)
owners = harness._owners(ep)
rng = np.random.default_rng((seed * 13 + 7) % (2 ** 32))
VFOV = camera.vertical_fov_deg(camera.THERMAL_DIAGONAL_FOV_DEG, 640, 512)
HALF_V = math.radians(VFOV / 2.0)
HALF_H = math.atan(math.tan(HALF_V) * 640 / 512)
sm = np.asarray(obs["site_map"], dtype=float)
count = int(round(sm[0])); fence = sm[1:1 + 2 * count].reshape(count, 2) + np.asarray(ep.dock_position[:2])
lo, hi = fence.min(0), fence.max(0)
frames = []


def inside(x, y):
    n, c = len(fence), False
    for i in range(n):
        (x1, y1), (x2, y2) = fence[i], fence[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def shoot(eye, heading, tilt, step, kind, rng_m=None):
    """One thermal frame from an eye, facing a compass heading with the camera tilted."""
    h, t = math.radians(heading), math.radians(tilt)
    fwd = np.array([math.sin(h) * math.cos(t), math.cos(h) * math.cos(t), math.sin(t)])
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    shot = camera.View(feed="thermal", eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=640, height=512, vertical_fov_deg=VFOV, sees=True, step=step)
    try:
        theft_mod.show(env, ep, shot)
        decoys.place(env, ep, step, [shot])
        frame, objects = camera._thermal_frame(env, ep, shot)
        ep.camera["captures"] += 1
    except Exception as exc:  # noqa: BLE001
        print("draw failed", exc, file=sys.stderr)
        return
    img = (np.asarray(frame) * 255).round().clip(0, 255).astype(np.uint8)
    labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
    eg = theft_mod._ground(env, ep, eye[0], eye[1])
    frames.append(dict(decision=0, image="feed", feed="thermal", step=step, img=img, labels=labs, hag=float(eye[2] - eg),
                       night=night, state=None, aim=kind, range=None if rng_m is None else round(rng_m, 1),
                       tilt=round(tilt, 1)))


def around(x, y, z, step, kind):
    """A frame from 15-130 m away with the point anywhere in the middle 80 % of it."""
    for _ in range(12):
        r = float(rng.uniform(15.0, 130.0)) if rng.random() < 0.8 else float(rng.uniform(15.0, 45.0))
        az = rng.uniform(0, 2 * math.pi)
        ex, ey = x + r * math.sin(az), y + r * math.cos(az)
        if not inside(ex, ey):
            continue
        eg = theft_mod._ground(env, ep, ex, ey)
        if not np.isfinite(eg):
            continue
        eye = np.array([ex, ey, eg + rng.uniform(15.5, 20.0)])
        to = np.array([x, y, z]) - eye
        bearing = math.degrees(math.atan2(to[0], to[1]))
        dep = math.degrees(math.atan2(to[2], math.hypot(to[0], to[1])))
        heading = bearing + math.degrees(HALF_H) * rng.uniform(-0.8, 0.8)
        tilt = float(np.clip(dep + math.degrees(HALF_V) * rng.uniform(-0.8, 0.8), -80.0, -5.0))
        shoot(eye, heading, tilt, step, kind, r)
        return


men = ep.theft.men if ep.theft is not None else []
first = min((ep.theft.story.due_s(n) for n in range(len(men))), default=0.0)
times = sorted(set(float(t) for t in np.linspace(max(30.0, first + 40.0), 385.0, 6)))
for t in times:
    step = int(round(t / SIM_DT))
    for n, man in enumerate(men):
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE:
            continue
        g = theft_mod._ground(env, ep, fr.x, fr.y)
        for _ in range(per):
            around(fr.x, fr.y, g + 0.9, step, "thief")
    for p in decoys.positions(ep, step):
        if rng.random() < 0.7:
            around(p[0], p[1], p[2] + 0.3, step, "dog")
    for _ in range(3):
        for _try in range(20):
            ex, ey = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
            if inside(ex, ey):
                break
        else:
            continue
        eg = theft_mod._ground(env, ep, ex, ey)
        if np.isfinite(eg):
            shoot(np.array([ex, ey, eg + rng.uniform(15.5, 20.0)]), rng.uniform(0, 360), rng.uniform(-55.0, -8.0), step, "random")
with gzip.open(out, "wb", compresslevel=3) as fh:
    pickle.dump(dict(result=dict(seed=seed, night=night), frames=frames), fh)
env.close()
print(json.dumps(dict(seed=seed, frames=len(frames), night=night,
                      thief_boxes=sum(sum(1 for l in f["labels"] if l[0] == "thief") for f in frames))))
