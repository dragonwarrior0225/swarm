"""Every close-up in a time window: the zoom net's detections next to the true labels in that zoom view.
  python dbg/zoom_truth.py AGENT_PY SEED T0 T1"""
import sys, math
sys.path.insert(0, "/root/swarm_dev")
import numpy as np
import harness
from swarm.challenge_families.solar_patrol import sensor_noise

G = {}
_orig = harness.make_env_with_initial_obs
def grab(task):
    env, obs = _orig(task); G["env"] = env; return env, obs
harness.make_env_with_initial_obs = grab
agent_path, seed, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
agent = harness.load_agent(agent_path)
base = agent._zoom_back
def zb(observation, state):
    k, wait = len(agent.zoom_log), agent.zoom_wait
    base(observation, state)
    if len(agent.zoom_log) <= k or wait is None:
        return
    env = G["env"]; ep = env._solar
    if not (t0 <= ep.time_s <= t1):
        return
    view = sensor_noise.shown_view(ep, "zoom")
    image = observation["zoom"]
    dets = agent.zoom_net(image)
    labs = harness._labels(env, ep, view, harness._owners(ep)) if view is not None else []
    info = agent.zoom_log[-1]
    print(f"t {ep.time_s:.1f} track {info['track']} p {info['p']} dog {info['dog']} | dets {[(d[0], round(d[1], 2), [int(v) for v in d[2:]]) for d in dets[:5]]}")
    print(f"      labels {[(l[0], l[1], [int(v) for v in l[2:6]], l[6]) for l in labs]}")
agent._zoom_back = zb
res = harness.run(agent_path, seed, agent=agent)
