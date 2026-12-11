"""What the drone is told about the wind while it turns over the dock (development): take off, hover 18 m over the dock
for 80 s, log the two wind readings every 2 s beside the seed's true wind.   python dbg/an1207/wind_probe.py SEED OUT_JSON"""
import contextlib, io, json, math, sys
sys.path.insert(0, "/root/swarm")
import numpy as np
from swarm.constants import SIM_DT
from swarm.utils.env_factory import make_env_with_initial_obs
from swarm.challenge_families.solar_patrol import reference_pilot as RP
from swarm.challenge_families.solar_patrol import wind
from swarm.challenge_families.solar_patrol.task import solar_patrol_task
from swarm.challenge_families.solar_patrol.contract import ACTION_DIM, ACTION_INDEX, MAX_CLIMB_MPS, MAX_DESCENT_MPS, MAX_HORIZONTAL_MPS

from swarm.challenge_families.solar_patrol import dock as dock_mod, airframe, drone_state, flight_limit, ground_distance


class _WindOnly:
    """The patrol's runtime with nothing drawn, but with the aircraft's state and the wind readings kept up."""

    def __init__(self, runtime):
        self._runtime = runtime

    def __getattr__(self, name):
        return getattr(self._runtime, name)

    def post_step_update(self, env):
        ep = env._solar
        ep.step += 1
        dock_mod.update(env, ep)
        airframe.update(env, ep)
        drone_state.update(env, ep)
        wind.update(env, ep)
        flight_limit.update(env, ep)
        ground_distance.update(env, ep)
        if env._collision:
            ep.end("collision")


seed, out = int(sys.argv[1]), sys.argv[2]
with contextlib.redirect_stdout(io.StringIO()):
    env, _obs = make_env_with_initial_obs(solar_patrol_task(seed=seed, sim_dt=SIM_DT), wrap_runtime=_WindOnly)
env._update_min_clearance = env._computeObs = env._computeReward = env._computeInfo = RP._unread
ep = env._solar
dock = np.asarray(ep.dock_position, dtype=float)
steady = wind._steady(env)
rows, pressed = [], False
step = 0
while ep.time_s < 90.0:
    a = np.zeros(ACTION_DIM, dtype=np.float32)
    if ep.phase == "docked":
        if not pressed:
            a[ACTION_INDEX["take_off"]] = 1.0; pressed = True
    elif ep.phase == "flying":
        pos = np.asarray(env.pos[0], dtype=float)
        d = dock[:2] - pos[:2]
        yaw = float(env.rpy[0, 2]); c, s = math.cos(yaw), math.sin(yaw)
        a[ACTION_INDEX["move_forward"]] = float(np.clip((d[0] * c + d[1] * s) / MAX_HORIZONTAL_MPS, -1, 1))
        a[ACTION_INDEX["move_right"]] = float(np.clip((d[0] * s - d[1] * c) / MAX_HORIZONTAL_MPS, -1, 1))
        vz = float(np.clip(dock[2] + 18.0 - pos[2], -MAX_DESCENT_MPS, MAX_CLIMB_MPS))
        a[ACTION_INDEX["move_up"]] = vz / (MAX_CLIMB_MPS if vz >= 0 else MAX_DESCENT_MPS)
        a[ACTION_INDEX["turn"]] = 0.5
    _o, _r, term, trunc, _i = env.step(a[None, :])
    step += 1
    if abs(ep.time_s / 2.0 - round(ep.time_s / 2.0)) < 1e-6:
        w = ep.wind
        rows.append([round(ep.time_s, 1), ep.phase, w["estimate_mps"], int(w["estimate_sector"]), w["dock_mps"],
                     round(float(env.pos[0][2] - dock[2]), 1), round(float(w["felt"]), 3)])
    if term or trunc or ep.outcome.end_reason:
        break
blow = wind.blowing_toward(env)
json.dump(dict(seed=str(seed), strength=wind.strength(seed), night=bool(wind.is_night(seed)), steady=[round(float(v), 3) for v in steady],
               speed=round(float(np.hypot(*steady)), 3), blowing=[round(float(v), 4) for v in blow],
               from_deg=round(float(np.degrees(np.arctan2(-blow[0], -blow[1])) % 360.0), 1) if float(np.hypot(*blow)) > 0 else None,
               scale=ep.wind["scale"], turn=list(ep.wind["turn"]), gauge_share=ep.wind["gauge_share"], rows=rows), open(out, "w"))
env.close()
print(json.dumps(dict(seed=str(seed), strength=wind.strength(seed), rows=len(rows))))
