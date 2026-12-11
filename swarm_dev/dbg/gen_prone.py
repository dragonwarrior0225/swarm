"""Render men LYING FLAT (the "hide" reaction) for training the night colour and zoom nets (development only).

The other renderers keep the drone docked, so nobody ever reacts and no man in their frames lies flat; but at night
most men the patrol never confirms heard the drone first and hid flat, where the night colour net finds 20-32 % of
them (thermal 78-100 %) and the zoom net reads them weakly. Here each man, once inside and at work, is made to hear a
drone that is never there: he takes the hide reaction and, as the drone never goes away, stays flat. Then, 4-40 s
later, he is shot as the patrol would see him: zoom close-ups (12-90 m, the agent's aiming error, night vision at
night, stream compression), wide colour frames (night camera at night, stream compression) and thermal frames, both
from eyes 15.5-20 m over the ground with him anywhere in the middle 80 %. Labels are the judge's boxes.

  python dbg/gen_prone.py SEED OUT_PKL_GZ
"""
import contextlib, gzip, io, json, math, pickle, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np
from dataclasses import replace
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import camera, decoys, zoom, sensor_noise
from swarm.challenge_families.solar_patrol import theft as theft_mod
import harness

seed, out = int(sys.argv[1]), sys.argv[2]
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
night = bool(env._sun.night)
if not night:   # night only: by day the patrol's misses are not men lying flat
    with gzip.open(out, "wb", compresslevel=3) as fh:
        pickle.dump(dict(result=dict(seed=seed, night=night), frames=[]), fh)
    print(json.dumps(dict(seed=seed, night=night, frames=0))); sys.exit(0)
ep.zoom["night_mode"] = "on"
ep.zoom["night_vision"] = night
owners = harness._owners(ep)
rng = np.random.default_rng((seed * 31 + 11) % (2 ** 32))
ZVFOV = camera.vertical_fov_deg(zoom.LENS_DIAGONAL_FOV_DEG[7], 640, 480)
sm = np.asarray(obs["site_map"], dtype=float)
count = int(round(sm[0])); fence = sm[1:1 + 2 * count].reshape(count, 2) + np.asarray(ep.dock_position[:2])
frames = []
theft = ep.theft
men = theft.men if theft is not None else []


def inside(x, y):
    n, c = len(fence), False
    for i in range(n):
        (x1, y1), (x2, y2) = fence[i], fence[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def shoot_zoom(target, step, kind):
    r, az = rng.uniform(12.0, 90.0), rng.uniform(0, 2 * math.pi)
    ex, ey = target[0] + r * math.sin(az), target[1] + r * math.cos(az)
    eg = theft_mod._ground(env, ep, ex, ey)
    if not np.isfinite(eg):
        return
    eye = np.array([ex, ey, eg + rng.uniform(16.0, 22.0)])
    aim = np.asarray(target, dtype=float) + rng.normal(0, 0.6 + 0.01 * r, 3) * np.array([1, 1, 0.4])
    fwd = aim - eye; fwd /= np.linalg.norm(fwd)
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    shot = camera.View(feed="colour", eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=640, height=480, vertical_fov_deg=ZVFOV, sees=True, step=step)
    try:
        decoys.place(env, ep, step, [shot])
        frame, objects = zoom._draw(env, ep, shot, 7)
    except Exception as exc:  # noqa: BLE001
        print("zoom draw failed", exc, file=sys.stderr)
        return
    img = (np.asarray(sensor_noise.stream_look(frame)) * 255).round().clip(0, 255).astype(np.uint8)[:, :, :3]
    labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
    frames.append(dict(decision=0, image="zoom", feed="colour", step=step, img=img, labels=labs,
                       hag=float(eye[2] - eg), night=night, state=None, aim=kind, range=round(r, 1)))


def shoot_wide(feed, x, y, z, step, kind, far_m):
    W, H = (640, 512) if feed == "thermal" else (640, 480)
    vfov = camera.vertical_fov_deg(camera.THERMAL_DIAGONAL_FOV_DEG if feed == "thermal" else camera.WIDE_DIAGONAL_FOV_DEG, W, H)
    half_v = math.radians(vfov / 2.0); half_h = math.atan(math.tan(half_v) * W / H)
    for _ in range(12):
        r = float(rng.uniform(10.0, far_m))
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
        heading = bearing + math.degrees(half_h) * rng.uniform(-0.8, 0.8)
        tilt = float(np.clip(dep + math.degrees(half_v) * rng.uniform(-0.8, 0.8), -80.0, -10.0))
        h, t = math.radians(heading), math.radians(tilt)
        fwd = np.array([math.sin(h) * math.cos(t), math.cos(h) * math.cos(t), math.sin(t)])
        up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
        shot = camera.View(feed=feed, eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                           width=W, height=H, vertical_fov_deg=vfov, sees=True, step=step)
        try:
            theft_mod.show(env, ep, shot)
            decoys.place(env, ep, step, [shot])
            if feed == "thermal":
                frame, objects = camera._thermal_frame(env, ep, shot)
                img = (np.asarray(frame) * 255).round().clip(0, 255).astype(np.uint8)
            else:
                frame, objects = camera.colour_frame(env, shot, camera.night_camera(env, camera.WIDE_LENS, shot, True, ep.seed,
                                                                                    ep.camera["captures"]), byte_frame=True)
                img = (np.asarray(sensor_noise.stream_look(frame)) * 255).round().clip(0, 255).astype(np.uint8)[:, :, :3]
            ep.camera["captures"] += 1
        except Exception as exc:  # noqa: BLE001
            print("wide draw failed", exc, file=sys.stderr)
            return
        labs = harness._labels(env, ep, replace(shot, objects=objects), owners)
        frames.append(dict(decision=0, image="feed", feed=feed, step=step, img=img, labels=labs, hag=float(eye[2] - eg),
                           night=night, state=None, aim=kind, range=round(r, 1), tilt=round(tilt, 1)))
        return


def force_hide(n, man, t0):
    """Man n hears a drone at t0 that never leaves: he hides (lies flat) at his next seam and stays down."""
    th = man.thief
    object.__setattr__(th, "reaction", "hide")
    man.about, man.hears, man.noticed_at, man.reacting = True, True, t0, ""
    man.actor.interrupt(lambda a, man=man: theft_mod._react(a, man, theft, t0 + float(th.react_delay_s)))


# each man: the first time he is inside at work after his arrival + 20-120 s, then made to hide
plan = []
for n, man in enumerate(men):
    due = float(theft.story.due_s(n))
    t = due + float(rng.uniform(20.0, 120.0))
    t0 = None
    while t < 320.0:
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE:
            break
        if theft.site.holds(fr.x, fr.y) and not str(fr.stage).startswith("out"):
            t0 = t
            break
        t += 2.0
    if t0 is None:
        continue
    force_hide(n, man, t0)
    plan.append((n, t0))
shots = 0
for n, t0 in plan:
    man = men[n]
    for dt in sorted(rng.choice([4.0, 7.0, 12.0, 20.0, 30.0, 40.0], size=3, replace=False)):
        t = t0 + float(dt)
        if t > 385.0:
            continue
        # every man's track must be written to t before a picture at t (show() reads them all)
        for m2 in men:
            m2.actor.at(t)
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE or "hide" not in str(fr.stage):
            continue
        step = int(round(t / SIM_DT))
        g = theft_mod._ground(env, ep, fr.x, fr.y)
        for _ in range(2):
            shoot_zoom((fr.x, fr.y, g + 0.35), step, "prone")
        if night:
            shoot_wide("colour", fr.x, fr.y, g + 0.3, step, "prone", 60.0)
            shoot_wide("colour", fr.x, fr.y, g + 0.3, step, "prone", 35.0)
        shoot_wide("thermal", fr.x, fr.y, g + 0.3, step, "prone", 70.0)
        shots += 1
with gzip.open(out, "wb", compresslevel=3) as fh:
    pickle.dump(dict(result=dict(seed=seed, night=night), frames=frames), fh)
env.close()
flat = 0
for f in frames:
    for l in f["labels"]:
        if l[0] == "thief" and l[6] and (l[4] - l[2]) > 1.3 * (l[5] - l[3]):
            flat += 1
print(json.dumps(dict(seed=seed, night=night, men=len(men), hid=len(plan), moments=shots, frames=len(frames),
                      zoom=sum(f["image"] == "zoom" for f in frames), colour=sum(f.get("feed") == "colour" and f["image"] == "feed" for f in frames),
                      thermal=sum(f.get("feed") == "thermal" for f in frames), flat_boxes=flat)))
