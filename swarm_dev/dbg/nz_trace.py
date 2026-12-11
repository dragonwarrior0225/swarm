"""Why a man was never zoomed: once a second while he is inside, his true place and stage, the drone's distance, whether
he is in the shown wide frame (box height), and the agent's tracks near him (age, wide score, zooms, flags).
  python dbg/nz_trace.py AGENT_PY SEED MAN [EVERY_S]"""
import sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.constants import SIM_DT
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab

agent_path, seed, man = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
every = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
agent = harness.load_agent(agent_path)
base = agent._act
last = {"t": -99}
def act(obs):
    out = base(obs)
    env = G.get("env")
    if env is None or env._solar.theft is None:
        return out
    ep = env._solar; th = ep.theft; t = ep.time_s
    if t - last["t"] < every - 1e-6:
        return out
    m = th.men[man]
    fr = m.actor.at(ep.step * SIM_DT)
    if fr.index < 0 or not m.entered:
        return out
    last["t"] = t
    drone = np.asarray(env.pos[0], dtype=float)
    xy = np.array([fr.x, fr.y]) - np.asarray(ep.dock_position[:2])
    inside = bool(th.site.holds(fr.x, fr.y))
    d2 = float(np.hypot(*(drone[:2] - np.array([fr.x, fr.y]))))
    view = sensor_noise.shown_view(ep, "feed")
    hpx = None
    if view is not None:
        for kind, ident, l, tt, r, b, ins in harness._labels(env, ep, view, harness._owners(ep)):
            if kind == "thief" and int(ident) == man:
                hpx = round(float(b - tt), 1)
    near = []
    for i, tr in enumerate(agent.tracks):
        dd = float(np.hypot(*(np.asarray(tr["xy"]) - xy)))
        if dd < 10.0 and agent.n - tr["last_n"] <= 50:
            near.append((i, round(dd, 1), round((agent.n - tr["last_n"]) / 10, 1), round(float(tr["seen"][0]), 2), tr.get("zooms", 0),
                         "D" if tr.get("dead") else "", tr.get("man"), tr.get("deferred", 0), "far" if tr.get("far") else "",
                         "run" if tr.get("runner") else "", round(agent._inside_by(np.asarray(tr["xy"])), 1)))
    st = np.asarray(obs["state"], dtype=float)
    print(f"t {t:6.1f} {'IN ' if inside else 'out'} {str(fr.stage)[:14]:14s} {str(m.reacting or ''):10s} hears {int(bool(m.hears))} "
          f"d {d2:5.1f} h {drone[2]:4.1f} feed {view.feed if view is not None else None} hpx {hpx} | zl {agent.zooms_left} "
          f"wait {agent.zoom_wait is not None} lg {agent.__dict__.get('linger') is not None} home {agent.homing} | tracks {near}")
    return out
agent._act = act
res = harness.run(agent_path, str(seed), agent=agent)
print({k: res[k] for k in ("valid", "missed", "false_alarms", "end")})
