"""Render 7x close-ups for training the zoom network, in train62.py's recorded-frame format (development only).

The drone stays docked, so nobody reacts. At several times, close-ups are aimed as the agent aims them: at each thief
(his body, off-centre by the agent's aiming error), at each dog, and at spots near the men where the wide detector
fires on nothing; from 12-90 m away and 16-22 m over the ground, through the zoom's own draw (night vision at night)
and the stream's compression. Every object is labelled with the box the judge reads (body only, specks left out).

  python dbg/gen_zoom.py SEED OUT_PKL_GZ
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
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
night = bool(env._sun.night)
ep.zoom["night_mode"] = "on"
ep.zoom["night_vision"] = night
owners = harness._owners(ep)
rng = np.random.default_rng((seed * 7 + 3) % (2 ** 32))
vfov = camera.vertical_fov_deg(zoom.LENS_DIAGONAL_FOV_DEG[7], 640, 480)
frames = []


def shoot(target, step, kind):
    r, az = rng.uniform(12.0, 90.0), rng.uniform(0, 2 * math.pi)
    ex, ey = target[0] + r * math.sin(az), target[1] + r * math.cos(az)
    eg = theft_mod._ground(env, ep, ex, ey)
    eye = np.array([ex, ey, eg + rng.uniform(16.0, 22.0)])
    aim = np.asarray(target, dtype=float) + rng.normal(0, 0.6 + 0.01 * r, 3) * np.array([1, 1, 0.4])
    fwd = aim - eye; fwd /= np.linalg.norm(fwd)
    up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
    shot = camera.View(feed="colour", eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                       width=640, height=480, vertical_fov_deg=vfov, sees=True, step=step)
    try:
        decoys.place(env, ep, step, [shot])
        frame, objects = zoom._draw(env, ep, shot, 7)
    except Exception as exc:
        print("draw failed", exc, file=sys.stderr)
        return
    view = replace(shot, objects=objects)
    img = (np.asarray(sensor_noise.stream_look(frame)) * 255).round().clip(0, 255).astype(np.uint8)[:, :, :3]
    labs = harness._labels(env, ep, view, owners)
    frames.append(dict(decision=0, image="zoom", feed="colour", step=step, img=img, labels=labs,
                       hag=float(eye[2] - eg), night=night, state=None, aim=kind, range=round(r, 1)))


men = ep.theft.men if ep.theft is not None else []
first = min((ep.theft.story.due_s(n) for n in range(len(men))), default=0.0)
times = sorted(set(float(t) for t in np.linspace(max(30.0, first + 40.0), 380.0, 6)))
for t in times:
    step = int(round(t / SIM_DT))
    for n, man in enumerate(men):
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE:
            continue
        g = theft_mod._ground(env, ep, fr.x, fr.y)
        for _ in range(3):
            shoot((fr.x, fr.y, g + 0.9), step, "thief")
        if rng.random() < 0.5:
            off = rng.uniform(3.0, 10.0); a = rng.uniform(0, 2 * math.pi)
            x, y = fr.x + off * math.sin(a), fr.y + off * math.cos(a)
            shoot((x, y, theft_mod._ground(env, ep, x, y) + 0.5), step, "near")
    for p in decoys.positions(ep, step):
        if rng.random() < 0.5:
            shoot((p[0], p[1], p[2] + 0.3), step, "dog")
with gzip.open(out, "wb", compresslevel=3) as fh:
    pickle.dump(dict(result=dict(seed=seed, night=night), frames=frames), fh)
env.close()
print(json.dumps(dict(seed=seed, frames=len(frames), thief_boxes=sum(sum(1 for l in f["labels"] if l[0] == "thief") for f in frames), night=night)))
