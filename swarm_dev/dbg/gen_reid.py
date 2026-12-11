"""Render many 7x close-ups of every thief of a seed, from where a patrolling drone could take them, for training the
look network (development only). The drone stays docked, so nobody reacts; each man is shown as his script has him at
several times, from random places 12-60 m away and 16-22 m over the ground, through the zoom's own draw (night vision
at night) and the stream's compression.

  python dbg/gen_reid.py SEED OUT_NPZ [VIEWS_PER_MAN_PER_TIME]
"""
import contextlib, io, json, math, sys
sys.path.insert(0, "/root/swarm_dev"); sys.path.insert(0, "/root/swarm")
import numpy as np, cv2
from dataclasses import replace
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol import zoom, camera, sensor_noise, reports, intruders
from swarm.challenge_families.solar_patrol import theft as theft_mod
import harness
sys.path.insert(0, "/root/swarm_dev/dbg")
from collect_crops import attrs

seed, out = int(sys.argv[1]), sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 4
with contextlib.redirect_stdout(io.StringIO()):
    env, obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT))
ep = env._solar
if ep.theft is None:
    np.savez_compressed(out, crops=np.zeros((0, 128, 64, 3), np.uint8), meta="[]"); print(json.dumps(dict(seed=seed, crops=0))); sys.exit(0)
night = bool(env._sun.night)
ep.zoom["night_mode"] = "on"
ep.zoom["night_vision"] = night
owners = harness._owners(ep)
cat = intruders.catalogue()
rng = np.random.default_rng(seed % (2 ** 32))
vfov = camera.vertical_fov_deg(zoom.LENS_DIAGONAL_FOV_DEG[7], 640, 480)
first = min(ep.theft.story.due_s(n) for n in range(len(ep.theft.men)))
times = sorted(set(float(t) for t in np.linspace(first + 45.0, 385.0, 7)))
crops, meta = [], []
for t in times:
    step = int(round(t / SIM_DT))
    for n, man in enumerate(ep.theft.men):
        fr = man.actor.at(t)
        if fr.index == theft_mod.GONE:
            continue
        g = theft_mod._ground(env, ep, fr.x, fr.y)
        body = np.array([fr.x, fr.y, g + 0.9])
        for _ in range(per):
            r, az = rng.uniform(12.0, 60.0), rng.uniform(0, 2 * math.pi)
            ex, ey = fr.x + r * math.sin(az), fr.y + r * math.cos(az)
            eg = theft_mod._ground(env, ep, ex, ey)
            eye = np.array([ex, ey, eg + rng.uniform(16.0, 22.0)])
            aim = body + rng.normal(0, 0.4, 3) * np.array([1, 1, 0.5])
            fwd = aim - eye; fwd /= np.linalg.norm(fwd)
            up = np.array([0.0, 0.0, 1.0]) - fwd[2] * fwd; up /= np.linalg.norm(up)
            shot = camera.View(feed="colour", eye=tuple(map(float, eye)), forward=tuple(map(float, fwd)), up=tuple(map(float, up)),
                               width=640, height=480, vertical_fov_deg=vfov, sees=True, step=step)
            try:
                frame, objects = zoom._draw(env, ep, shot, 7)
            except Exception as exc:
                print("draw failed", exc, file=sys.stderr); continue
            view = replace(shot, objects=objects)
            img = sensor_noise.stream_look(frame)
            u8 = (np.asarray(img) * 255).round().clip(0, 255).astype(np.uint8)[:, :, :3]
            boxes = reports.object_boxes(view, owners)
            for (kind, ident), (l, tt, rr, b) in boxes.items():
                if kind != "thief" or b - tt < 24 or rr - l < 6:
                    continue
                L, T, R, B = max(0, int(l)), max(0, int(tt)), min(640, int(rr)), min(480, int(b))
                crops.append(cv2.resize(u8[T:B, L:R], (64, 128), interpolation=cv2.INTER_AREA))
                m2 = ep.theft.men[ident]
                meta.append(dict(seed=seed, man=int(ident), night=night, step=step, src="gen", box=[l, tt, rr, b],
                                 range=round(float(math.hypot(*(eye[:2] - body[:2]))), 1), inside=bool(theft_mod.inside(ep, ident, step)),
                                 stage=str(m2.actor.at(t).stage), attrs=attrs(m2.thief.dress, cat)))
np.savez_compressed(out, crops=np.array(crops, dtype=np.uint8).reshape(-1, 128, 64, 3), meta=json.dumps(meta, default=str))
env.close()
print(json.dumps(dict(seed=seed, crops=len(crops), men=len(set(m["man"] for m in meta)), night=night)))
